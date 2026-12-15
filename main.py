from whalley_wilmott_hedging import WhalleyWilmottHedging
from ib_client import TestApp, run_loop
from ibapi.contract import Contract
import threading
import time

port = 7497
symbol = 'AMD'

def main():
    app = TestApp(symbol=symbol, dry_run=False)
    app.connect('127.0.0.1', port, clientId=0)
    api_thread = threading.Thread(target=run_loop, args=(app,), daemon=True)
    api_thread.start()
    
    if not app.connected_event.wait(timeout=10):
        print('[ERROR] Could not connect to TWS')
        app.disconnect()
        return

    app.reqPositions()
    if not app.positions_event.wait(timeout=10):
        print('[ERROR] No positions received')
        app.disconnect()
        return
    
    if len(app.found_options) == 0:
        print(f'[INFO] No option on {symbol} in account, nothing to hedge.')
        app.disconnect()
        return

    if len(app.found_options) > 1:
        print(f'[STOP] {len(app.found_options)} options on {symbol} found. The hedger currently supports only one.')
        for c, pos in app.found_options:
            print(f'{pos:+d} × {c.right} {c.strike} {c.lastTradeDateOrContractMonth}')
        app.disconnect()
        return

    contract, position = app.found_options[0]
    app.set_option_contract(contract, position)
    print(f'[INFO] Hedge: {position:+d} × {symbol} {contract.right} {contract.strike} {contract.lastTradeDateOrContractMonth}, shares in account: {app.stock_position}')

    hedger = WhalleyWilmottHedging(risk_aversion=0.01, contracts=position, b=1, r= 0.05, multiplier = int(contract.multiplier))
    hedger.current_stock_holdings = app.stock_position
    app.hedger = hedger

    app.reqContractDetails(app.nextId(), contract)
    app.reqMarketDataType(1) #1 =live, 2 = frozen, 3 = delayed
    app.reqMktData(app.nextId(), contract, '100,101,106', False, False, [])

    print("[INFO] Receiving market data. Press Ctrl+C to quit.\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[INFO] Stopped by user. Disconnecting")
    finally:
        app.disconnect()


if __name__ == '__main__':
    main()