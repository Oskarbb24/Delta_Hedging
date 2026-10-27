from ibapi.client import EClient
from ibapi.wrapper import EWrapper
from ibapi.ticktype import TickTypeEnum
from ibapi.contract import Contract
from ibapi.order import Order
import threading
from datetime import datetime


class TestApp(EClient, EWrapper):

    def __init__(self, symbol, dry_run=True):
        EClient.__init__(self, self)
        self.orderId = 0
        self.hedger = None
        self.symbol = symbol                    
        self.option_contract = None  
        self.expiry_date = None
        self.found_options = []

        self.connected_event = threading.Event()
        self.contract_event = threading.Event()
        self.positions_event = threading.Event()
        
        self.dry_run = dry_run                
        
        self.stock_position = 0               
        self.option_position = 0              
        self.pending_order_id = None          
        self.hedging_active = True            

    def nextValidId(self, orderId: int):
        self.orderId = orderId
        self.connected_event.set()

    def nextId(self):
        self.orderId += 1
        return self.orderId

    def error(self, reqId, errorCode, errorString, advancedOrderReject=""):
        if errorCode not in [2104, 2106, 2108, 2158, 10349]:
            print(f'[ERROR] reqId: {reqId}, Code: {errorCode} -> {errorString}')
        if reqId == self.pending_order_id and errorCode in (201, 202):     # 201 = rejected, 202 = cancelled
            print('[WARNING] Order not executed, lock released')
            self.pending_order_id = None

    def contractDetails(self, reqId, contractDetails):
        c = contractDetails.contract
        print(f" Symbol:       {c.symbol}")
        print(f" ConId:        {c.conId}")
        print(f" Expiration:   {c.lastTradeDateOrContractMonth}")
        print(f" Strike:       {c.strike}")
        print(f" Right:        {'Call' if c.right == 'C' else 'Put'}")
        print(f" Multiplier:   {c.multiplier}")
        print(f" Currency:     {c.currency}")

    def contractDetailsEnd(self, reqId):
        print('[INFO] Contract details received.\n')
        self.contract_event.set()

    def tickOptionComputation(self, reqId, tickType, tickAttrib, impliedVol, delta, optPrice, pvDividend, gamma, vega, theta, undPrice):
        #ignore bid/ask/last
        if tickType not in (TickTypeEnum.MODEL_OPTION, TickTypeEnum.DELAYED_MODEL_OPTION):
            return

        tick_type_str = TickTypeEnum.to_str(tickType)

        iv_str = f"{impliedVol * 100:.2f}%" if impliedVol is not None and impliedVol > 0 else "N/A"
        delta_str = f"{delta:.4f}" if delta is not None else "N/A"
        gamma_str = f"{gamma:.4f}" if gamma is not None else "N/A"
        vega_str = f"{vega:.4f}" if vega is not None else "N/A"
        theta_str = f"{theta:.4f}" if theta is not None else "N/A"
        opt_price_str = f"${optPrice:.2f}" if optPrice is not None else "N/A"
        und_str = f"${undPrice:.2f}" if undPrice is not None else "N/A"

        print(f"[GREEKS ({tick_type_str})] Underlying: {und_str} | Option price: {opt_price_str} | IV: {iv_str}")
        print(f"  -> Delta: {delta_str} | Gamma: {gamma_str} | Vega: {vega_str} | Theta: {theta_str}")

        # Time to maturity in years (365-day convention)
        ttm = (self.expiry_date - datetime.now()).total_seconds() / (3600 * 24 * 365)

        if delta is None or gamma is None:
            return

        if self.hedger is None or not self.hedging_active:
            return

        if self.pending_order_id is not None:
            return

        trade = self.hedger.process_ticks(delta, gamma, ttm)
        if trade != 0:
            self.place_hedge_orders(trade)

    def place_hedge_orders(self, trade):
        self.hedger.current_stock_holdings -= trade

        stock = Contract()
        stock.symbol = self.symbol
        stock.secType = 'STK'
        stock.exchange = 'SMART'
        stock.currency = 'USD'

        order = Order()
        order.action = 'BUY' if trade > 0 else 'SELL'
        order.totalQuantity = abs(trade)
        order.orderType = 'MKT'
        # Both default to True in this ibapi version and are rejected by newer TWS versions
        order.eTradeOnly = False
        order.firmQuoteOnly = False

        if self.dry_run:
            print(f'[Dry Run] would send: {order.action} {order.totalQuantity} {self.symbol}')
            self.hedger.current_stock_holdings += trade     # pretend the order was filled
            return

        self.pending_order_id = self.nextId()
        self.placeOrder(self.pending_order_id, stock, order)
        print(f'[Order] sent: {order.action} {order.totalQuantity} {self.symbol} (orderId: {self.pending_order_id})')

    def orderStatus(self, orderId, status, filled, remaining, avgFillPrice,
                    permId, parentId, lastFillPrice, clientId, whyHeld, mktCapPrice):
    
        print(f'[STATUS] orderId {orderId}: {status}, filled {filled}, remaining {remaining}')
        if orderId == self.pending_order_id and status in ('Filled', 'Cancelled', 'ApiCancelled', 'Inactive'):
            self.pending_order_id = None

    def execDetails(self, reqId, contract, execution):
        
        if contract.secType != 'STK' or contract.symbol != self.symbol:
            return
        shares = int(execution.shares)
        change = shares if execution.side == 'BOT' else -shares     # IB reports 'BOT' (bought) or 'SLD' (sold)
        self.hedger.current_stock_holdings += change
        print(f'[EXECUTED] {execution.side} {shares} @ {execution.price} → holdings {self.hedger.current_stock_holdings}')

    def position(self, account, contract, position, avgCost):
        if contract.symbol != self.symbol:
            return                                       

        if not self.positions_event.is_set():
            self.collect_startup_position(contract, int(position))     
        else:
            self.handle_position_change(contract, int(position))       

    def collect_startup_position(self, contract, position):
    
        if contract.secType == 'STK':
            self.stock_position = position
        elif contract.secType == 'OPT' and position != 0:
            self.found_options.append((contract, position))

    def handle_position_change(self, contract, position):
    
        if contract.secType == 'STK':
            self.stock_position = position
            self.check_stock_position()
        elif contract.secType == 'OPT':
            if self.is_our_option(contract):
                self.option_position = position
                self.on_option_position_changed()
            elif position != 0:
                print(f'[WARNING] New option {contract.right} {contract.strike} in account, will NOT be hedged.')

    def positionEnd(self):
        self.positions_event.set()

    def is_our_option(self, contract):
        oc = self.option_contract
        return (contract.secType == 'OPT'
                and contract.symbol == oc.symbol
                and contract.right == oc.right
                and contract.lastTradeDateOrContractMonth == oc.lastTradeDateOrContractMonth
                and abs(contract.strike - oc.strike) < 1e-6)   # strike is a float, compare with tolerance

    def check_stock_position(self):   
        if self.hedger is None or self.pending_order_id is not None:
            return                          
        if self.stock_position != self.hedger.current_stock_holdings:
            print(f'[WARNING] Stock holdings according to IB: {self.stock_position}, '
                  f'according to hedger: {self.hedger.current_stock_holdings}')

    def on_option_position_changed(self):
        if self.hedger is None:
            return
        if self.option_position == 0:
            self.hedging_active = False
            print(f'[WARNING] Option position closed → hedging stopped. '
                  f'Please check stock holdings ({self.hedger.current_stock_holdings}) and close them if necessary.')
        elif self.option_position != self.hedger.contracts:
            print(f'[INFO] Option position changed:{self.hedger.contracts} → {self.option_position}')
            self.hedger.contracts = self.option_position
            self.hedging_active = True

    def set_option_contract(self, contract, position):
        contract.exchange = 'SMART'       
        self.option_contract = contract
        self.option_position = position
        self.expiry_date = datetime.strptime(contract.lastTradeDateOrContractMonth, '%Y%m%d').replace(hour=22)

def run_loop(app: TestApp):
    app.run()
