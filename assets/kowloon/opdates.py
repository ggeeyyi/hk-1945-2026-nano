import sqlite3,glob
def dates():
    c=sqlite3.connect("file:"+glob.glob("data/age/*gpkg")[0]+"?mode=ro",uri=True)
    c.execute("pragma temp_store=MEMORY")
    sql="""select b.BuildingID,b.BuildingNameEN,group_concat(distinct substr(o.OPDate,1,10)), group_concat(distinct o.OPNo) from Building b JOIN BuildingRelateOPStructure br USING(BuildingCSUID) JOIN OPStructure os USING(BuildingStructureID) JOIN OP o USING(OPNo) where b.BuildingID BETWEEN 1108235000 and 1108247480 OR b.BuildingID>1800000000 group by b.BuildingID"""
    result={id:(name,date,op) for id,name,date,op in c.execute(sql)}
    c.close()
    return result
if __name__=='__main__':
    import re
    for id,(name,date,op) in dates().items():
        if name and re.search(r"ARTUS|MUSEA|VICTORIA TOWERS|SUNTOWER|MOONTOWER|SKYTOWER|STARTOWER|SORRENTO|WATERFRONT TOWER|CULLINAN|OCEAN CENTRE|PENINSULA HOTEL|ELEMENTS|THE HARBOURSIDE|COMMERCE CENTRE|MASTERPIECE|LANGHAM PLACE|MARCO POLO HONGKONG HOTEL|REGENT HONG KONG|THE GATEWAY|STAR HOUSE|K11 ATELIER|OCEAN TERMINAL|HONG KONG PALACE|M\+|WKCDA|IGC|PING AN TOWER|UBS TOWER",name,re.I): print(id,name,date,op)
