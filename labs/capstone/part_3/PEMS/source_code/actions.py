from pause import pause
from clear_screen import clear
from save_pems import save_pems
from copy import deepcopy
from pathlib import Path
from pprint import pprint as pp
import json

delay = 10
debug = True
def show_debug(state):
    # DEBUG: remove when the Holdings report is done
    if debug:
        pp(state['holdings'][state['trd_day']])
        pp(state['corp_actions'])
        pause(delay)

def select_client(state):
    clear()
    
    state['client_idx'] = None
    
    clients = state['clients']
    
    if len(clients) == 0:
        print('You have no clients. Create a client')
        pause(2)
        return False   # returning False will keep you on the same menu    
    else:        
        for idx, client in enumerate(clients, 1):
            print(f"{idx}) {client['name']}")

        print()
        txt = 'choice: '
        while True:
            entry = input(txt).strip()
            if entry == '':
                return False          # cancel: stay on Client Management
            try:
                choice = int(entry)
                if 1 <= choice <= len(clients):
                    break
            except ValueError:
                pass
            txt = 'Enter a valid choice (Enter to cancel): '
        
        state['client_idx'] = choice - 1        
        
        rebuild_holdings(state) 
         # DEBUG: remove when the Holdings report is done
        show_debug(state)  

def create_client(state):
    clear()
    state['client_idx'] = None
    state['advance'] = True
    state['holdings'] = {0: {}}     # new client starts with nothing
    state['corp_actions'] = []      # and no corporate actions
    
    name = input("Enter Client Name: ").strip()
    email = input("Enter Client Email: ").strip()
    phone = input('Enter Client Phone Number: ').strip()    

    if '' in(name, email, phone):
        print('Client not created') 
        pause(2)
        return False        
    
    clients = state['clients'] # just a reference for easy access
       
    client = {'name':name,
              'email': email,
              'phone': phone,
              'transactions': []}     
    
    clients.append(client)
    state['client_idx'] = len(clients) - 1  

    transaction_created = contribution(state) 

    if transaction_created:                
        print('Client Created check json')        
    else:        
        del clients[state['client_idx']]
        print('Transaction failed, Client Not Created')

    pause(2)
    return False    

def contribution(state):    
    client = state['clients'][state['client_idx']]
    transactions = client['transactions']
    next_trns_id = len(transactions) + 1

    txt = 'Enter cash contribution: '
    
    while True:
        cash = input(txt).strip()
        if cash == '' : 
            print('Transaction not created')
            pause(2)
            return False
        try:
            cash = float(cash)
            if round(cash,2) <= 0 : raise ValueError
            break
        except ValueError:
            txt = 'Enter a value greater than 0: '    

    transaction = {'trans_id': next_trns_id,
                    'trd_day': state['trd_day'],
                    'trans_type': 'CONTRIBUTION',
                    'ticker': '$$$$',
                    'shares': round(cash, 2),
                    'cps'   : 1.00,
                    'tot_cst': round(cash * 1.00, 2),
                    'div_amnt': 0,
                    'shares_before': 1,
                    'shares_after': 1
        } 

    transactions.append(transaction)
    print('Transaction created check json')    
    save_pems(state)
    update_holdings(state)    
    pause(2)

    show_debug(state)
    return True

def withdrawal(state):
    client = state['clients'][state['client_idx']]
    transactions = client['transactions']
    next_trns_id = len(transactions) + 1

    txt = 'Enter cash withdrawal: '
    
    while True:
        cash = input(txt).strip()
        if cash == '' : 
            print('Transaction not created')
            pause(2)
            return False
        try:
            cash = float(cash)
            if round(cash,2) <= 0 : raise ValueError
            break
        except ValueError:
            txt = 'Enter a value greater than 0: '  

    if round(state['holdings'][state['trd_day']]['$$$$']['shares'], 2) < round(cash, 2):
        print(f"You do not have enough cash to withdraw ${cash:.2f}")
        pause(2)
        return False      

    transaction = {'trans_id': next_trns_id,
                    'trd_day': state['trd_day'],
                    'trans_type': 'WITHDRAWAL',
                    'ticker': '$$$$',
                    'shares': round(cash, 2),
                    'cps'   : 1.00,
                    'tot_cst': round(cash * 1.00, 2),
                    'div_amnt': 0,
                    'shares_before': 1,
                    'shares_after': 1
        } 

    transactions.append(transaction)
    print('Transaction created check json')   
    save_pems(state)
    update_holdings(state)    
    pause(2)
    show_debug(state)
    return True
    

def buy(state):
    
    # Get valid ticker
    txt = 'Which stock would you like to buy, enter valid ticker: '
    while True:
        ticker = input(txt).upper().strip()
        if ticker == '' : return False

        data_day = state['market_data'][0]   
        
        if ticker not in data_day:
            txt = "Enter a valid ticker: "
        else:
            break
    
    trd_day = state['trd_day']
    
    price = prior_price(state, ticker, trd_day)
    
    txt = "How many shares would you like to buy: "
    while True:
        shares = input(txt).strip()
        if shares == '': return False
        
        try:
            shares = int(shares)
            if shares <= 0:
                txt = 'Enter a positive number of shares: '
            elif round(shares * price, 2) > round(state['holdings'][trd_day]['$$$$']['shares'],2):
                print("You don't have enough cash!!")
                pause(2)
                clear()
            else:
                break
        except ValueError:
            txt = 'Enter a positive integer: '
    
    client = state['clients'][state['client_idx']]
    transactions = client['transactions']

    transaction = {'trans_id': len(transactions) + 1,
                    'trd_day': state['trd_day'],
                    'trans_type': 'BUY',
                    'ticker': ticker,
                    'shares': shares,
                    'cps'   : round(price,2),
                    'tot_cst': round(shares * price, 2),
                    'div_amnt': 0,
                    'shares_before': 1,
                    'shares_after': 1
    } 
    transactions.append(transaction)
    
    update_holdings(state)  

    transaction = {'trans_id': len(transactions) + 1,
                    'trd_day': state['trd_day'],
                    'trans_type': 'SELL',
                    'ticker': '$$$$',
                    'shares': round(shares * price, 2),
                    'cps'   : 1.00,
                    'tot_cst': round(shares * price, 2),
                    'div_amnt': 0,
                    'shares_before': 1,
                    'shares_after': 1
    }
    transactions.append(transaction)

    print('Transaction created check json')    
    save_pems(state)
    update_holdings(state)    
    pause(2)
    # DEBUG: remove when the Holdings report is done
    show_debug(state) 
    return True

def sell(state):
    
    trd_day = state['trd_day']
    
    txt = 'Which stock would you like to sell, enter valid ticker: '
    while True:
        
        ticker = input(txt).upper().strip()
        if ticker == '' : return False

        if ticker == '$$$$':
            print("You can't sell cash, use withdrawal")
            pause(2)
            clear()
            continue
        
        position = state['holdings'][trd_day].get(ticker, {'shares': 0, 'total_cost': 0 }) 
        
        if position['shares'] == 0:
            print(f'{ticker} not held')
            pause(2)
            clear()
            txt = 'Enter a ticker you own: '            
        else:
            break        
    
    price = prior_price(state, ticker, trd_day)
    
    txt = "How many shares would you like to sell: "
    while True:
        shares = input(txt).strip()
        if shares == '': return False
        
        try:
            shares = int(shares)
            if shares <= 0:
                txt = 'Enter a positive number of shares: '
            elif position['shares'] < shares:
                print(f"You only have {position['shares']} shares of {ticker} to sell!!")
                pause(2)
                clear()
            else:
                break
        except ValueError:
            txt = 'Enter shares to sell: '    

    client = state['clients'][state['client_idx']]
    transactions = client['transactions']

    transaction = {'trans_id': len(transactions) + 1,
                    'trd_day': state['trd_day'],
                    'trans_type': 'SELL',
                    'ticker': ticker,
                    'shares': shares,
                    'cps'   : round(price,2),
                    'tot_cst': round(shares * price, 2),
                    'div_amnt': 0,
                    'shares_before': 1,
                    'shares_after': 1
    } 
    transactions.append(transaction)
    
    update_holdings(state)  

    transaction = {'trans_id': len(transactions) + 1,
                    'trd_day': state['trd_day'],
                    'trans_type': 'BUY',
                    'ticker': '$$$$',
                    'shares': round(shares * price, 2),
                    'cps'   : 1.00,
                    'tot_cst': round(shares * price, 2),
                    'div_amnt': 0,
                    'shares_before': 1,
                    'shares_after': 1
    }
    transactions.append(transaction)

    print('Transaction created check json')   
    save_pems(state)
    update_holdings(state)    
    pause(2)
    show_debug(state)
    return True
    

def adv_trd_day(state):
    

    if state['trd_day'] >= 99:
        print('Your Simulation has ended')
        pause(2)
        return False

    state['trd_day'] += 1

    DATA = (Path(__file__).parent.parent / "data").resolve()
    with open(DATA / "trd_day.json", "w", encoding="utf-8") as file:
        json.dump(state['trd_day'],file) 

    rebuild_holdings(state)

    # DEBUG: remove when the Holdings report is done
    show_debug(state)

    print(f"Trade day is now {state['trd_day']}")
    pause(2)
    return False 


def update_holdings(state):
    
    positions = state['holdings']
    client_idx = state['client_idx']
    if state['advance']:
        positions[state['trd_day']] = deepcopy(positions.get(state['trd_day'] - 1, {}))
        state['advance'] = False
        return

    client = state['clients'][client_idx]
    transactions = client['transactions']
    transaction = transactions[-1]
    trd_day = state['trd_day']
    ticker = transaction['ticker']

    positions[trd_day][ticker] = positions[trd_day].get(ticker,{'shares':0,'total_cost':0})

    if transaction['trans_type'] in ['CONTRIBUTION', 'BUY']:
        positions[trd_day][ticker]['shares'] +=  transaction['shares']
        positions[trd_day][ticker]['total_cost'] += transaction['shares'] * transaction['cps']

    elif transaction['trans_type'] in ['WITHDRAWAL', 'SELL']:
        avg_price = positions[trd_day][ticker]['total_cost'] / positions[trd_day][ticker]['shares']
        positions[trd_day][ticker]['shares'] -=  transaction['shares']
        positions[trd_day][ticker]['total_cost'] -= transaction['shares'] * avg_price

    if round(positions[trd_day][ticker]['shares'], 2) == 0:
       if ticker == '$$$$':
           positions[trd_day][ticker]['total_cost'] = 0   # clear float residue
           positions[trd_day][ticker]['shares'] = 0
       else:
           del positions[trd_day][ticker]

    

def rebuild_holdings(state):
    client = state['clients'][state['client_idx']]
    transactions = client['transactions']
    state['corp_actions'] = []
    corp_actions = state['corp_actions']

    state['holdings'] = {0: {}}
    state['advance'] = False

    for day in range(1, state['trd_day'] + 1):
        state['holdings'][day] = deepcopy(state['holdings'][day - 1])

        # apply corporate actions
        cur_market_data = state['market_data'][day]
        holdings = state['holdings'][day]        

        for ticker in list(holdings):
            if ticker != '$$$$':
                ticker_data = cur_market_data[ticker]
                if ticker_data['div'] != 0:
                    # create cash transactions
                    cash_div = ticker_data['div'] * holdings[ticker]['shares']
                    corp_action = {'trans_id': 'CA' + str(len(corp_actions) + 1),
                                    'trd_day': day,
                                    'trans_type': 'DIV',
                                    'ticker': ticker,
                                    'shares': holdings[ticker]['shares'],
                                    'cps'   : ticker_data['div'],
                                    'tot_cst': round(cash_div, 2),
                                    'div_amnt': ticker_data['div'],
                                    'shares_before': 1,
                                    'shares_after': 1
                    }
                    corp_actions.append(corp_action)
                    holdings['$$$$']['shares'] += round(cash_div, 2)
                    holdings['$$$$']['total_cost'] += round(cash_div, 2)

                cash_in_lieu = 0
                if ticker_data['split_in'] != ticker_data['split_out']:
                    shares = holdings[ticker]['shares']
                    split_shares = holdings[ticker]['shares'] * ticker_data['split_out'] / ticker_data['split_in']

                    if split_shares != int(split_shares):
                        frac_shares = split_shares - int(split_shares)
                        holdings[ticker]['total_cost'] = (holdings[ticker]['total_cost'] / split_shares) * int(split_shares)

                        cash_in_lieu = round(frac_shares * prior_price(state, ticker, day), 2)
                        holdings['$$$$']['shares'] += cash_in_lieu
                        holdings['$$$$']['total_cost'] += cash_in_lieu

                    corp_action = {'trans_id': 'CA' + str(len(corp_actions) + 1),
                                    'trd_day': day,
                                    'trans_type': 'SPLIT',
                                    'ticker': ticker,
                                    'shares': shares,
                                    'cps'   : 0,
                                    'tot_cst': cash_in_lieu,
                                    'div_amnt': 0,
                                    'shares_before': shares,
                                    'shares_after': int(split_shares)
                    }
                    corp_actions.append(corp_action)

                    if int(split_shares) == 0:
                        del holdings[ticker]
                    else:
                        holdings[ticker]['shares'] = int(split_shares)
        
        for transaction in transactions:
            if transaction['trd_day'] != day:
                continue

            ticker = transaction['ticker']

            state['holdings'][day][ticker] = state['holdings'][day].get(ticker, {'shares': 0, 'total_cost': 0})

            position = state['holdings'][day][ticker]

            if transaction['trans_type'] in ['CONTRIBUTION', 'BUY']:
                position['shares'] += transaction['shares']
                position['total_cost'] += transaction['shares'] * transaction['cps']

            elif transaction['trans_type'] in ['WITHDRAWAL', 'SELL']:
                avg_price = position['total_cost'] / position['shares']
                position['shares'] -= transaction['shares']
                position['total_cost'] -= transaction['shares'] * avg_price

            if round(position['shares'], 2) == 0:
                if ticker == '$$$$':
                    position['shares'] = 0
                    position['total_cost'] = 0
                else:
                    del state['holdings'][day][ticker]

def prior_price(state, ticker, day):
    '''
    Price of one share at the opening of `day`:
    the previous day's close, adjusted for that day's dividend and split.
    '''
    close = state['market_data'][day - 1][ticker]['price']   # yesterday's close
    today = state['market_data'][day][ticker]                # today's corporate actions

    price = close - today['div']                             # ex-dividend
    price = price * today['split_in'] / today['split_out']   # post-split
    return round(price, 2) 

actions = {
    "select_client": select_client,    
    "create_client": create_client,
    "contribution": contribution,
    "withdrawal": withdrawal,
    "buy": buy,
    "sell": sell,
    "adv_trd_day": adv_trd_day
}