# from .BrokerInterface import BrokerInterface


type PrimarySymbol = str
type BymaTicker = str
type MepKey = str

def get_usd_ticker(mep_key: MepKey) -> BymaTicker:
  return mep_key + "D"

def get_ars_ticker(mep_key: MepKey) -> BymaTicker:
  return mep_key