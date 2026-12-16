"""Wall-clock estimates and a candidate frame schedule. Does not submit jobs."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median


HERE = Path(__file__).resolve().parent
BENCH = HERE.parent / "fix" / "final64" / "bench"
WORKERS = 32
TOTAL = 8160
CUTS = (
    ("saikung", 1, 360), ("lion", 361, 720), ("peak", 721, 5040),
    ("lion", 5041, 5460), ("saikung", 5461, 5940), ("ngong", 5941, 6420),
    ("tsing", 6421, 6840), ("taio", 6841, 7260), ("tst", 7261, TOTAL))
ANCHORS = (901, 2859, 3459, 4861)
SCENARIOS = ("low_s", "expected_s", "high_s")


def year(f):
    return min(2026., max(1945., 1945+(f-1081)*9/400))


def zones():
    """Classify each complete peak build interval by the closest benchmark year."""
    groups = {}
    for number, (shot, a, b) in enumerate(CUTS, start=1):
        for start in range(a, b+1, 180 if shot=="peak" else b-a+1):
            end = start+179 if shot=="peak" else b
            if shot=="peak":
                anchor = min(ANCHORS, key=lambda f: abs(year(f)-year((start+end)/2)))
                label = f"{number:02}_{shot}_{anchor:04}"
            else:
                anchor = (a+b+1)//2
                label = f"{number:02}_{shot}"
            item = groups.setdefault(label, dict(shot=shot, shot_number=number,
                                     start=start, anchor=anchor, intervals=[]))
            item["end"] = end
            item["intervals"].append((start,end))
    return groups


ZONES = zones()
ZONE_AT = {f:k for k,g in ZONES.items() for first,last in g["intervals"] for f in range(first,last+1)}


def inputs():
    files = sorted(p for p in BENCH.glob("*.json") if p.stem.isdigit())
    if len(files)!=64:
        raise ValueError(f"stage3/fix/final64/bench 仅找到 {len(files)}/64 条基准帧记录，未生成新预测。")
    digest = hashlib.sha256()
    data = []
    for path in files:
        raw = path.read_bytes()
        d = json.loads(raw)
        if path.name!=f'{d["frame"]:04d}.json':
            raise ValueError(f"{path.name} 与帧号不符")
        digest.update(path.name.encode()+b"\0"+raw)
        data.append(d)
    return data, digest.hexdigest()


def timings(data):
    grouped = {k:[] for k in ZONES}
    if len(data)!=64 or len({r["frame"] for r in data})!=64:
        raise ValueError("必须有 64 条不同帧号的记录")
    if len({r["revision"] for r in data})!=1:
        raise ValueError("多版基准帧混用")
    for r in data:
        f = r["frame"]
        if f not in ZONE_AT or ZONES[ZONE_AT[f]]["shot"]!=r["shot"]:
            raise ValueError(f"镜头和帧号冲突 {f}")
        if ((r["width"],r["mode"],r["samples"])!=(3840,"final",192)
                or r["engine"]!="CYCLES" or len(r["gpu"])!=1 or "H100" not in r["gpu"][0]
                or not r["oidn_gpu"] or r["composite"]!="GPU"):
            raise ValueError(f"帧 {f} 非统一 4K 正式配置或设备不符")
        b, t, s = r["build_s"], r["total_s"], r["render_s"]
        if not all(math.isfinite(x) for x in (b,t,s)) or b<0 or s<=0 or b+s>t+1e-3:
            raise ValueError(f"帧 {f} 计时异常")
        grouped[ZONE_AT[f]].append(r)
    rates = {}
    for name, samples in grouped.items():
        first = [r for r in samples if r["build_s"]>0]
        warm = [r for r in samples if r["build_s"]==0]
        if not first or not warm:
            raise ValueError(f"{name} 缺少首帧或连续帧，无法计算该段实测中位数")
        def times(rows):
            values = [r["total_s"] for r in rows]
            return dict(zip(SCENARIOS,(min(values),median(values),max(values))))
        cold, steady = times(first), times(warm)
        rates[name] = dict(first= cold, warm=steady,
                           first_frames=sorted(r["frame"] for r in first),
                           warm_frames=sorted(r["frame"] for r in warm),
                           build_median_s=median(r["build_s"] for r in first),
                           startup_delta_s=cold["expected_s"]-steady["expected_s"])
    return rates


def cost(r, n):
    # total_s already includes scene build for first frames and file output for all.
    return {k: r["first"][k]+(n-1)*r["warm"][k] for k in SCENARIOS}


def dispatch(rates, lengths):
    queue = []
    for name,g in ZONES.items():
        n = lengths[name]
        for a,b in g["intervals"]:
            if (b-a+1)%n:
                raise ValueError("分片帧数不能整除场景区间")
            for start in range(a,b+1,n):
                queue.append(dict(start=start, end=start+n-1, shot=g["shot"], zone=name, frames=n,
                                  worker=None, order=None, **cost(rates[name],n)))
    # Longest-processing-time first, ties resolved by frame number and worker index.
    loads = {k:[0.]*WORKERS for k in SCENARIOS}
    order = [0]*WORKERS
    for block in sorted(queue, key=lambda r: (-r["expected_s"],r["start"])):
        w = min(range(WORKERS),key=loads["expected_s"].__getitem__)
        order[w] += 1
        block.update(worker=w,order=order[w])
        for k in SCENARIOS:
            loads[k][w] += block[k]
    wall = {k:max(v) for k,v in loads.items()}
    mean_load = sum(loads["expected_s"])/WORKERS
    return dict(blocks=queue, wall=wall, worker_loads_s=loads, worker_blocks=order,
                mean_load_s=mean_load, tail_s=wall["expected_s"]-mean_load,
                gpu_hours=mean_load*WORKERS/3600)


def validate(blocks):
    next_frame = 1
    for row in sorted(blocks,key=lambda x:x["start"]):
        a,b = row["start"],row["end"]
        if (a!=next_frame or b-a+1!=row["frames"] or not 1<=a<=b<=TOTAL or
                not 0<=row["worker"]<WORKERS or
                not any(lo<=a<=b<=hi for lo,hi in ZONES[row["zone"]]["intervals"])):
            raise ValueError(f"帧分片冲突 {row}")
        next_frame = b+1
    if next_frame!=TOTAL+1:
        raise ValueError("尾帧缺失")
    for w in range(WORKERS):
        steps = sorted(r["order"] for r in blocks if r["worker"]==w)
        if not steps or steps!=list(range(1,len(steps)+1)):
            raise ValueError(f"进程 {w} 任务顺序错误")


def choose(rates):
    """Compare the 60-frame plan with shorter splits, retaining a 2-minute target floor."""
    baseline = {k:60 for k in rates}
    original = dispatch(rates,baseline)
    lengths, best = baseline, original
    # Equal sub-blocks of one second of film avoid tiny tails. At each target,
    # leave a zone at 60 when 60 frames already take less than the target.
    sizes = (2,3,4,5,6,10,12,15,20,30,60)
    breakpoints = sorted({120.} | {cost(r,n)["expected_s"]+1e-7
                         for r in rates.values() for n in sizes[:-1] if cost(r,n)["expected_s"]>=120})
    seen = {tuple(baseline.values())}
    for threshold in breakpoints:
        candidate = {k:next((n for n in sizes if cost(r,n)["expected_s"]>=threshold),60)
                     for k,r in rates.items()}
        signature = tuple(candidate.values())
        if signature in seen:
            continue
        seen.add(signature)
        trial = dispatch(rates,candidate)
        # Ties at one second of wall time favour fewer rebuilds.
        def score(plan):
            return round(plan["wall"]["expected_s"]),len(plan["blocks"])
        if score(trial)<score(best):
            best,lengths = trial,candidate
    validate(best["blocks"])
    return best, lengths, original["wall"], len(seen)


def forecast(data, source_hash):
    rates = timings(data)
    plan, lengths, baseline, candidates = choose(rates)
    blocks = plan.pop("blocks")
    zone_summary = {}
    for name,g in ZONES.items():
        selected = [block for block in blocks if block["zone"]==name]
        zone_summary[name] = dict(**g,**rates[name], block_frames=lengths[name],
                                  block_count=len(selected), frames=g["end"]-g["start"]+1,
                                  total_gpu_s=sum(b["expected_s"] for b in selected))
    summary = dict(bench_frames=len(data),bench_sha256=source_hash, revision=data[0]["revision"],
                   total_frames=TOTAL, workers=WORKERS, nodes=4, block_count=len(blocks),
                   min_block_s=min(b["expected_s"] for b in blocks),
                   max_block_s=max(b["expected_s"] for b in blocks),
                   baseline_60=baseline, candidates=candidates, zones=zone_summary, **plan)
    return summary,blocks


def duration(seconds):
    h, remain = divmod(round(seconds),3600)
    m,s = divmod(remain,60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def report(info):
    low, central, high = (duration(info["wall"][k]) for k in SCENARIOS)
    text = [
        "# 32 张 H100 渲染 8,160 帧的预计用时", "",
        f"按 4 个节点各 8 卡、每卡一个进程，预计墙钟用时 **{central}**。以各段实测最短和最长用时分别复算，"
        f"同一分配方案下的情景范围为 **{low} 至 {high}**。时长格式为时、分、秒。", "",
        f"共 {info['block_count']} 块，各块预计工时合计 {info['gpu_hours']:.2f} GPU 小时。"
        f"若 {WORKERS} 张卡同时起止，按最慢进程计算，整组占用约 {WORKERS*info['wall']['expected_s']/3600:.2f} GPU 小时。"
        f"完全均分相当于 {duration(info['mean_load_s'])}，最长进程多用 {info['tail_s']:.1f} 秒。"
        f"固定每块 60 帧时预计用时 {duration(info['baseline_60']['expected_s'])}。", "",
        "| 镜头分区 | 影片帧号 | 首帧数 | 后续帧数 | 首帧中位秒 | 后续帧中位秒 | 每块帧数 | 块数 | GPU 分钟 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name,z in info["zones"].items():
        text.append(f"| {name} | {z['start']}–{z['end']} | {len(z['first_frames'])} | {len(z['warm_frames'])} | "
                    f"{z['first']['expected_s']:.2f} | {z['warm']['expected_s']:.2f} | {z['block_frames']} | "
                    f"{z['block_count']} | {z['total_gpu_s']/60:.2f} |")
    text += ["", "## 估算依据和限制", "",
        "- 仅使用 stage3/fix/final64/bench 的 64 条 4K 基准 JSON。按九镜分别估算，山顶每 180 帧以中点年份匹配 901、2859、3459、4861 帧中年份最近的样本组。首末停留按 1945 和 2026 年归类。",
        "- build_s 大于零的记录为首帧。每块计一次首帧 total_s 中位数，再加其余帧数乘以非首帧 total_s 中位数。首帧已含建场，所有帧均含引擎记录的输出时间。",
        f"- 在 {info['candidates']} 种方案中比较，按 60 帧的等长子块试分，优先保留至少 120 秒的工作量。"
        f"推荐块预计耗时 {info['min_block_s']:.1f}–{info['max_block_s']:.1f} 秒。按块预计耗时从长到短，依次交给累计任务最短的进程。",
        "- blocks.csv 按起帧排序，start 和 end 含端点。worker 是 0–31 的逻辑进程编号，每个进程按 order 从 1 开始执行。全表已检查连续、无重叠、无缺帧、不跨镜头或山顶构建区间。没有提交作业。",
        "- 情景范围取各段首帧和后续帧分别观测到的极值，保持分块及进程分配不变。样本集中在少数时点，单个首帧无法反映启动波动。该范围不具有统计置信水平，实际用时可能超出。",
        "- 单节点 8 卡的结果外推到 4 节点，假定各卡有相同的算力与主机资源。未计入排队、Blender 进程启动退出、额外跨节点存储争用、故障重试和电影编码。", ""]
    return "\n".join(text)


def export(summary, rows):
    csv_text = io.StringIO()
    writer = csv.DictWriter(csv_text,fieldnames=rows[0].keys(),lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow({k:round(v,5) if isinstance(v,float) else v for k,v in r.items()})
    outputs = {"blocks.csv":csv_text.getvalue(), "summary.json":json.dumps(summary,indent=2,allow_nan=False)+"\n",
               "estimate.md":report(summary)}
    for name,body in outputs.items():
        tmp = HERE/("."+name+".tmp")
        tmp.write_text(body, encoding="utf-8")
        tmp.replace(HERE/name)


def self_test():
    # Four peak groups of 6 frames and eight other groups of 5 frames.
    data = []
    for i,(name,z) in enumerate(ZONES.items()):
        for j in range(6 if z["shot"]=="peak" else 5):
            startup = 7 if j==0 else 0
            warm = 3+i*1.7
            data.append(dict(frame=z["anchor"]+j, shot=z["shot"], width=3840, mode="final",
                samples=192, revision=0, engine="CYCLES", gpu=["test H100"], oidn_gpu=True,
                composite="GPU", build_s=startup, render_s=warm-.2,
                total_s=warm+startup+(3 if j==0 else .05*(j%3-1))))
    summary, blocks = forecast(data, "synthetic")
    assert len(summary["zones"])==12 and sum(b["frames"] for b in blocks)==TOTAL
    assert all((b["start"]-721)//180==(b["end"]-721)//180 for b in blocks if b["shot"]=="peak")
    assert summary["wall"]["low_s"] <= summary["wall"]["expected_s"] <= summary["wall"]["high_s"]
    assert summary["wall"]["expected_s"] <= summary["baseline_60"]["expected_s"]+.5
    assert len(report(summary))>500 and min(summary["worker_blocks"])>0
    assert cost(summary["zones"]["01_saikung"],60)["expected_s"]==190
    for bad in [data[:-1], data[:-1]+data[:1], [dict(r,build_s=0) for r in data]]:
        try:
            timings(bad)
        except ValueError:
            continue
        raise AssertionError("invalid input accepted")
    print("Synthetic check passed. 64 records, 12 zones, 32 workers, frames 1–8160 exactly once. No files written.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true", help="Use synthetic data in memory without writing estimates")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    try:
        summary, rows = forecast(*inputs())
        export(summary,rows)
    except (ValueError,KeyError,TypeError,OSError) as exc:
        parser.error(str(exc))
    print("32 workers, blocks:",len(rows),"wall time:",duration(summary["wall"]["expected_s"]),
          "range:",duration(summary["wall"]["low_s"]),duration(summary["wall"]["high_s"]))
    print("stage3/predict/{estimate.md,blocks.csv,summary.json}")


if __name__=="__main__":
    main()
