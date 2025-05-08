# WebSocket API Documentation

This document describes the WebSocket API for the arbitrage server.

## Connection Details

- **WebSocket URL**: `ws://localhost:8000`
- **Protocol**: WebSocket (Standard)

## Message Types

The server broadcasts two types of JSON messages to all connected clients:

### 1. Price and Portfolio Update

Sent when there are updates to prices, arbitrage opportunities, or portfolio status.

```json
{
  "type": "strategy_response",
  "data": {
    "ordered_mep_bid": [
      {
        "properties": "of MepPrice object (serialized)"
      }
    ],
    "ordered_mep_ask": [
      {
        "properties": "of MepPrice object (serialized)"
      }
    ],
    "orders_list": [
      {
        "ticker": "AAPL",
        "action": "Buy",
        "quantity": 100,
        "price": 150.25,
        "cost": 15025.00
      }
    ],
    "ars": 950000.00,
    "usd": 1050.00
  }
}
```

### 2. Orders Update

Dedicated message sent whenever the orders list changes (after buy/sell operations).

```json
{
  "type": "orders_list",
  "data": [
    {
      "ticker": "AAPL",
      "action": "Buy",
      "quantity": 100,
      "price": 150.25,
      "cost": 15025.00
    },
    {
      "ticker": "MSFT",
      "action": "Sell",
      "quantity": 50,
      "price": 300.00,
      "cost": 15000.00
    }
  ]
}
```
## Data Structure
### OrderRow

All order entries in both message types follow this structure:

| Field     | Type   | Description                     |
|-----------|--------|---------------------------------|
| ticker    | string | Symbol of the security          |
| action    | string | Either "Buy" or "Sell"          |
| quantity  | number | Number of units                 |
| price     | number | Price per unit                  |
| cost      | number | Total transaction cost (calculated as price × quantity) |

### Response

The full response structure for Price and Portfolio Updates:

| Field              | Type             | Description                                       |
|--------------------|------------------|---------------------------------------------------|
| ordered\_mep\_bid  | array            | List of MEP bid opportunities by profitability     |
| ordered\_mep\_ask  | array            | List of MEP ask opportunities by profitability     |
| orders\_list       | array of OrderRow| Current list of all executed orders               |
| ars                | number           | Current ARS balance in the portfolio              |
| usd                | number           | Current USD balance in the portfolio              |

### Communication Model

* One-way communication (server to client only)
* No authentication required
* Clients receive broadcasts immediately upon connection
* Server automatically handles client disconnections
* Messages are sent asynchronously based on market data updates and order executions