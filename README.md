# bot-arbitraje-mep

> **Proyecto archivado, sin mantenimiento.** Proyecto de Arturo Rabey, desarrollado entre enero
> y octubre de 2025, con la participación de Miguel De Lillo
> ([@miguedelillo](https://github.com/miguedelillo)) en el desarrollo. No se actualizó desde
> entonces. **No hay garantía de que funcione**: la API de Primary pudo cambiar,
> y en el último estado de `master` parte de los tests no pasa (ver abajo). No es
> asesoramiento financiero; no lo uses con dinero real.

Bot de arbitraje del dólar MEP sobre bonos soberanos argentinos (AL/GD en pesos y en
dólares), conectado al mercado por la API de Primary (reMarkets y Veta). Mira en tiempo real el
tipo de cambio implícito en cada par de bonos y, cuando la diferencia entre dos pares cubre los
costos, arma la operación de compra y venta.

**El bot operó con dinero real**, con una cuenta en Veta, además de correr en reMarkets, el
entorno de prueba de Primary.

## Repositorios relacionados

- [`bot-arbitraje-mep-documentos`](https://github.com/arturorabey/bot-arbitraje-mep-documentos):
  el diseño y los análisis matemáticos (cálculo del MEP con tarifas, algoritmo de arbitraje,
  manejo de órdenes), escritos en Typst. Se pueden leer en PDF desde su
  [release](https://github.com/arturorabey/bot-arbitraje-mep-documentos/releases/latest).
- [`bot-arbitraje-mep-front`](https://github.com/arturorabey/bot-arbitraje-mep-front): un
  tablero en Svelte que recibe por websocket los precios, la cartera y las órdenes.

## Estado al último commit

- Los tests de `tests/`: 11 pasan, 10 fallan y 17 dan error; tres módulos de test no cargan
  porque quedaron viejos después de un refactor. No se corrigió nada al publicar: el código
  quedó como estaba.
- Para correrlo hacen falta las variables `LOGS_ROOT`, `LOGS_ERRORS`, `LOGS_PRICES`,
  `LOGS_ORDERS` y `LOGS_GENERAL`, un archivo `credenciales_<entorno>.yml` (ver
  `src/arbitrage_bot/scripts/load_creds.py`) y dos dependencias que faltan en
  `pyproject.toml`: `dacite` y `python-dotenv`.
- Hay 12 ramas. La última en la que se trabajó es `paralelism_sell_error_fix`.

## Qué se sacó antes de publicar

La historia de git se reescribió para quitar credenciales, números de cuenta, la base de
órdenes, certificados, archivos de instrumentos y las salidas de los notebooks. Los mails de
los commits se reemplazaron por los anónimos de GitHub. El resto de la historia (fechas,
autores y mensajes) es la original.

---

## README original (2025, en inglés)

Lo que sigue es el README que tenía el repositorio. Algunas rutas que nombra ya no existen
después de los refactors.

# MEP Arbitrage Bot

## Project Overview

This project implements a financial arbitrage system focused on the Argentine market, specifically targeting MEP (Mercado Electrónico de Pagos) operations. The system monitors price differences between ARS (Argentine Peso) and USD (US Dollar) denominated securities to identify and potentially execute profitable arbitrage opportunities.

## Architecture

The project is structured around several key components:

### WebSocket Server (`src/Server.py`)
- Acts as the central hub of the system
- Receives real-time market data
- Processes data through arbitrage strategies
- Broadcasts opportunities to connected clients

### Arbitrage Engine (`src/arbitrage/`)
- **Strategies.py**: Implements the arbitrage logic, particularly the `MepListStrategy`
- **Portfolio.py**: Manages asset positions, cash balances, and "parking" positions
- **OrderBook.py**: Maintains current bid/ask prices for tracked securities
- **Price.py**: Defines data structures for representing prices
- **BrokerInterface.py**: Abstract interface for executing trades

### Market Data Integration (`src/primary/`)
- WebSocket client that connects to market data providers (Primary/Veta)
- Symbol management for translating between different ticker formats

### Interfaces (`src/Interfaces/`)
- **MepKeyDictionary.py**: Manages mappings between MEP keys and their ARS/USD tickers
- **BymaTickerTranslator.py**: Translates between different ticker formats

## MEP Arbitrage Mechanism

The system focuses on MEP arbitrage, which exploits price differences in the implied exchange rate between ARS and USD denominated versions of the same securities:

1. **Data Collection**: The system tracks prices of various securities (primarily Argentine government bonds) in both ARS and USD denominations
2. **MEP Rate Calculation**: For each security, it calculates the implied exchange rate (MEP rate = ARS price / USD price)
3. **Opportunity Identification**: It identifies opportunities where the MEP rate differs significantly between securities
4. **Trade Execution**: When profitable opportunities are found (considering transaction costs), it executes trades:
   - Sell the security with the higher MEP rate (to get more ARS per USD)
   - Buy the security with the lower MEP rate (to get more USD per ARS)

## Securities Tracked

The system monitors several Argentine government bonds, as defined in `tickers.txt`:
- AL29, GD29, AL30, GD30, AL35, GD35, GD38, AL41, GD46, GD41

Each of these has both ARS and USD denominated versions (the USD versions have a "D" suffix in the system).

## Technical Implementation

- **Asynchronous Architecture**: Uses Python's `asyncio` for handling concurrent operations
- **Real-time Data Processing**: Continuously processes market data updates
- **Simulation Capability**: Includes a `FakeBroker` implementation for simulating trades
- **WebSocket Communication**: Both consumes market data and broadcasts opportunities via WebSockets

## Data Flow

1. The system connects to market data providers via WebSocket
2. Real-time price updates are received and stored in the OrderBook
3. The arbitrage strategy analyzes the OrderBook to identify opportunities
4. When opportunities are found, trades are simulated through the FakeBroker
5. Results are broadcast to connected clients via the WebSocket server

## Setup and Usage

### Prerequisites
- Python 3.9+
- Required packages (see `requirements.txt`)
- Access credentials for market data providers (Primary/Veta)

### Configuration
1. Update `tickers.txt` with the securities you want to track
2. Configure credentials in the appropriate location (see `src/primary/creds.py`)

### Running the Server
```bash
python run_server.py
```

### Pulling Data Only
```bash
python pull_data.py
```

## Project Structure

```
.
├── analisis/                  # Analysis notebooks and scripts
├── instruments/               # Pickled instrument data
├── src/                       # Main source code
│   ├── arbitrage/             # Arbitrage engine components
│   │   ├── BrokerInterface.py # Abstract interface for executing trades
│   │   ├── OrderBook.py       # Maintains current bid/ask prices
│   │   ├── Portfolio.py       # Manages asset positions and cash balances
│   │   ├── Price.py           # Price data structures
│   │   └── Strategies.py      # Arbitrage strategy implementations
│   ├── Interfaces/            # Interface definitions and utilities
│   │   ├── BymaTickerTranslator.py # Ticker translation utilities
│   │   └── MepKeyDictionary.py     # MEP key management
│   ├── primary/               # Integration with Primary/Veta
│   │   ├── client/            # API client implementations
│   │   │   ├── http.py        # HTTP client
│   │   │   └── websocket.py   # WebSocket client
│   │   ├── creds.py           # Credential management
│   │   ├── functions.py       # Utility functions
│   │   └── symbols.py         # Symbol management
│   ├── ArbitrageTable.py      # (Not analyzed)
│   ├── LiveData.py            # (Not analyzed)
│   ├── loadCreds.py           # (Not analyzed)
│   ├── Server.py              # WebSocket server implementation
│   └── Simulador.py           # (Not analyzed)
├── tests/                     # Test suite
├── pull_data.py               # Script to pull market data
├── requirements.txt           # Python dependencies
├── run_server.py              # Script to run the WebSocket server
└── tickers.txt                # List of securities to track
```

## Key Classes and Their Roles

### `MepListStrategy`
The main arbitrage strategy implementation that:
- Creates a list of MEP prices for all tracked securities
- Orders them by bid and ask prices
- Identifies the highest bid and lowest ask for arbitrage opportunities
- Executes trades when profitable opportunities are found

### `Portfolio`
Manages the portfolio state including:
- Cash positions in ARS and USD
- Asset positions
- "Parking" positions (likely related to regulatory settlement requirements)

### `OrderBook`
Maintains the current state of the market:
- Stores the latest bid/ask prices for each security
- Provides methods to update prices and retrieve them by ticker

### `WSClient`
Connects to market data providers:
- Establishes WebSocket connections
- Subscribes to price updates for specified securities
- Parses incoming messages into price objects

### `FakeBroker`
Simulates trade execution:
- Records buy and sell orders
- Logs trade details
- Does not actually execute trades on real markets

## Future Enhancements

Potential areas for improvement:
- Implement real broker interfaces for actual trade execution
- Add more sophisticated arbitrage strategies
- Improve error handling and recovery mechanisms
- Add monitoring and alerting capabilities
- Implement backtesting functionality
