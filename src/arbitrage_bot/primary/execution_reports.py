from dataclasses import dataclass

@dataclass
class AccountId:
    id: str

@dataclass
class InstrumentId:
    marketId: str
    symbol: str

@dataclass
class OrderReport:
    orderId: str
    clOrdId: str
    proprietary: str
    execId: str
    accountId: AccountId
    instrumentId: InstrumentId
    price: float
    orderQty: int
    ordType: str
    side: str
    timeInForce: str
    transactTime: str
    avgPx: float
    lastPx: float
    lastQty: int
    cumQty: int
    leavesQty: int
    status: str
    text: str

@dataclass
class OrderMessage:
    type: str
    orderReport: OrderReport

mensaje_cancelled = '''
    {
     "type":"or",
     "orderReport":{
       "orderId":"1128056",
       "clOrdId":"user14545967430231",
       "proprietary":"PBCP",
       "execId":"160127155448-fix1-1368",
       "accountId":{"id":"30"},
       "instrumentId":{"marketId":"ROFX","symbol":"DLR/DIC23"},
       "price":189,
       "orderQty":10,
       "ordType":"LIMIT",
       "side":"BUY",
       "timeInForce":"DAY",
       "transactTime":"20230204-11:41:54",
       "avgPx":0,
       "lastPx":0,
       "lastQty":0,
       "cumQty":0,
       "leavesQty":10,
       "status":"CANCELLED",
       "text":"Reemplazada"
     }
    }
    '''