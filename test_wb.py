import wbdata
indicators = [
    "NY.GDP.MKTP.CD", "NY.GDP.PCAP.CD", "NY.GDP.MKTP.KD.ZG",
    "SP.POP.TOTL", "SH.XPD.CHEX.GD.ZS", "SP.DYN.LE00.IN",
    "SE.XPD.TOTL.GD.ZS", "EN.ATM.CO2E.PC", "SL.UEM.TOTL.ZS", "SI.POV.GINI"
]
for ind in indicators:
    try:
        wbdata.get_dataframe({ind: "test"}, country="all")
        print(f"{ind}: OK")
    except Exception as e:
        print(f"{ind}: FAILED - {e}")
