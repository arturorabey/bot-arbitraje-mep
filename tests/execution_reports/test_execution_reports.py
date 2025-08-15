import json
from dacite import from_dict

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



def test_order_message_from_dict():
    json_str = '''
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
    data = json.loads(json_str)
    msg = from_dict(data_class=OrderMessage, data=data)
    assert msg.type == "or"
    assert msg.orderReport.orderId == "1128056"
    assert msg.orderReport.accountId.id == "30"
    assert msg.orderReport.instrumentId.marketId == "ROFX"
    assert msg.orderReport.instrumentId.symbol == "DLR/DIC23"
    assert msg.orderReport.price == 189
    assert msg.orderReport.status == "CANCELLED"
    assert msg.orderReport.text == "Reemplazada"