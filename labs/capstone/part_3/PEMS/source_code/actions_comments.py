'''
actions.py — the functions PEMS runs when you pick a menu option.

BIG IDEAS IN THIS FILE

1. The state dictionary
   Every action receives one argument, `state`. It is a dictionary that holds
   everything the program needs to remember while it runs: the logged-in PM,
   the list of clients, which client is selected, the current trading day,
   the market data, and the client's holdings. Passing one dictionary around
   is simpler than passing ten separate variables to every function.

2. Return values tell the menu system what to do next
   In pems.py, if an action returns False, the menu loop stays on the
   current menu. If it returns anything else (including None, which is what
   a function returns when it has no return statement), the menu loop moves
   on to the option's next_menu, if it has one.

3. Transactions are the source of truth
   The only thing we save to pems.json is each client's list of
   transactions: contributions, withdrawals, buys and sells. Holdings (how
   many shares of each stock and how much cash the client has) are never
   saved. They are DERIVED: we can always recompute them by replaying the
   transactions from day 1. This is why rebuild_holdings exists.

   The advantage: there is only one copy of the truth. If holdings were
   saved too, the two could disagree, and we would not know which was right.

4. Corporate actions (dividends and splits) are also derived
   They come from the market data, not from anything the user did, so we
   never save them. rebuild_holdings recomputes them every time and keeps
   them in state['corp_actions'] so the transaction report can show them.

5. Cash is a position too
   Cash is stored in holdings under the ticker '$$$$' with a price of 1.00
   per "share". So $500 of cash is 500 shares of '$$$$'. Every buy or sell
   creates TWO transactions: one for the stock and one for the cash. This
   is called double-entry bookkeeping: every trade has two sides.
'''

from pprint import pprint as pp
from pause import pause
from clear_screen import clear
from save_pems import save_pems
from del_pems import del_pems
from copy import deepcopy
from pathlib import Path
import json
import sys



def select_client(state):
    clear()
    # clients is a list. client_idx is the index number in that list of our selected client.
    # PEMS uses a dictionary called state to pass in information to our action functions
    state['client_idx'] = None

    # clients are the list of client dicts for logged in manager
    # NOTE: this is a reference, not a copy. state['clients'] points to the
    # same list that lives inside state['pems'], so any change we make to a
    # client here is automatically included when save_pems writes pems.json.
    clients = state['clients']

    if len(clients) == 0:
        print('You have no clients. Create a client')
        pause(2)
        return False   # returning False will keep you on the same menu
    else:
        # will print out each of our clients
        # enumerate(clients, 1) numbers the clients starting at 1 instead of 0,
        # because people count from 1 even though Python lists start at 0.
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

        # we update state['client_idx'] with the client we want to work with
        # The user typed a number starting at 1, so subtract 1 to get the list index.
        state['client_idx'] = choice - 1

        # Holdings are never saved, so every time we select a client we
        # recompute them from that client's transactions.
        rebuild_holdings(state)




        # the function returns none and goes back to PEMS.py inside the while loop
        # and navigates to client_workspace




def create_client(state):
    clear()
    state['client_idx'] = None
    # 'advance' tells update_holdings that this is a brand-new client with
    # no holdings yet, so it should start a fresh holdings dict for today.
    state['advance'] = True

    name = input("Enter Client Name: ").strip()
    email = input("Enter Client Email: ").strip()
    phone = input('Enter Client Phone Number: ').strip()

    # If any of the three answers is empty, don't create the client.
    if '' in(name, email, phone):
        print('Client not created')
        pause(2)
        return False

    clients = state['clients'] # just a reference for easy access

    #TODO:  finish creating a client
    client = {'name':name,
              'email': email,
              'phone': phone,
              'transactions': []}


    # we need to be careful here
    # we need to append client to clients so we can add a transaction
    # to this client
    clients.append(client)
    state['client_idx'] = len(clients) - 1  # the new client is the last one in the list

    # Every client must start with a cash contribution. contribution()
    # returns True if it created a transaction and False if the user cancelled.
    transaction_created = contribution(state)

    if transaction_created:
        print('Client Created check json')
    else:
        # if the transaction fails we need to remove the client we just appended
        # This "undo if the second step fails" pattern keeps our data
        # consistent: we never leave a client with no contribution.
        del clients[state['client_idx']]
        print('Transaction failed, Client Not Created')

    pause(2)
    return False

def contribution(state):
    client = state['clients'][state['client_idx']]
    transactions = client['transactions']
    # Transaction ids count up from 1. Because we only ever append to the
    # list, len(transactions) + 1 is always the next unused id.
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
            # raise ValueError sends us to the except block below, so a
            # zero or negative number is handled the same way as bad input.
            if round(cash,2) <= 0 : raise ValueError
            break
        except ValueError:
            txt = 'Enter a value greater than 0: '

    # Every transaction uses the same layout (the same keys). Keeping one
    # layout means the code that processes transactions and the transaction
    # report can treat every record the same way.
    transaction = {'trans_id': next_trns_id,
                    'trd_day': state['trd_day'],
                    'trans_type': 'CONTRIBUTION',
                    'ticker': '$$$$',               # cash
                    'shares': round(cash, 2),       # $1 of cash = 1 "share"
                    'cps'   : 1.00,                 # cost per share
                    'tot_cst': round(cash * 1.00, 2),
                    'div_amnt': 0,
                    'shares_before': 1,
                    'shares_after': 1
        }

    transactions.append(transaction)
    print('Transaction created check json')
    # after every transactions we need to save pems.json
    # Saving right away means a crash can never lose a transaction.
    save_pems(state)
    # Apply just this one new transaction to today's holdings.
    update_holdings(state)
    pause(5)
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


    # Check BEFORE creating the transaction: the client can't withdraw more
    # cash than they have. We round both sides to cents so tiny float
    # errors (like 99.99999999) don't cause a wrong answer.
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
    # after every transactions we need to save pems.json
    save_pems(state)
    update_holdings(state)
    pause(5)
    return True


def buy(state):
    '''
    1) ask for ticker
    2) get the price: yesterday's close, adjusted for today's corporate actions
    3) ask for shares
    4) check to see if we have enough cash
    5) generate buy ticker transaction
    6) generate sell cash
    7) save pems
    8) update holdings

    '''
    # Get valid ticker
    txt = 'Which stock would you like to buy, enter valid ticker: '
    while True:
        ticker = input(txt).upper().strip()
        if ticker == '' : return False

        # Every day of market data has the same tickers, so day 0 is a
        # convenient place to check whether a ticker exists.
        data_day = state['market_data'][0]

        # make sure ticker is in universe
        if ticker not in data_day:
            txt = "Enter a valid ticker: "
        else:
            break

    # Get the trade price.
    # Trades on trd_day happen at the previous day's closing price, because
    # today's close hasn't happened yet. But if the stock splits or pays a
    # dividend today, yesterday's close is no longer a fair price for a share.
    # prior_price adjusts it. (See the explanation above prior_price at the
    # bottom of this file.)
    trd_day = state['trd_day']

    # price = state['market_data'][trd_day - 1][ticker]['price']
    price = prior_price(state, ticker, trd_day)


    # get shares to buy
    txt = "How many shares would you like to buy: "
    while True:
        shares = input(txt).strip()
        if shares == '': return False

        # make sure we have enough cash
        try:
            shares = int(shares)
            if shares <= 0:
                txt = 'Enter a positive number of shares: '
            elif round(shares * price, 2) > state['holdings'][trd_day]['$$$$']['shares']:
                print("You don't have enough cash!!")
                pause(2)
                clear()
            else:
                break
        except ValueError:
            txt = 'Enter a positive integer: '

    # generate BUY ticker and SELL $$$$ transactions
    # Double entry: buying stock means we "sell" the same dollar amount of
    # cash. Two records, one for each side of the trade.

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

    # update_holdings applies only the LAST transaction in the list, so we
    # call it once after each of the two appends.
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
    # after every transactions we need to save pems.json
    save_pems(state)
    update_holdings(state)
    pause(5)
    return True

def sell(state):
    '''
    1) ask for ticker
    2) get the price: yesterday's close, adjusted for today's corporate actions
    3) ask for shares
    4) check to see if we have enough shares ***
    5) generate sell ticker transaction   ****
    6) generate buy cash
    7) save pems
    8) update holdings

    '''

    trd_day = state['trd_day']

    # Get valid ticker
    txt = 'Which stock would you like to sell, enter valid ticker: '
    while True:
        # get ticker
        ticker = input(txt).upper().strip()
        if ticker == '' : return False

        if ticker == '$$$$':
            print("You can't sell cash, use withdrawal")
            pause(2)
            clear()
            continue

        # check if we currently hold this ticker
        # .get(key, default) returns the default instead of raising a KeyError
        # when the key isn't there. If we don't own the stock, we get a
        # position with 0 shares, which the next check handles.
        position = state['holdings'][trd_day].get(ticker, {'shares': 0, 'total_cost': 0 })


        # if shares == 0 return to menu
        if position['shares'] == 0:
            print(f'{ticker} not held')
            pause(2)
            clear()
            txt = 'Enter a ticker you own: '
        else:
            break

    # we now have a ticker we own, get shares to sell

    # Get the trade price: same reasoning as in buy(). prior_price makes the
    # price match today's share count after any split or dividend.

    # price = state['market_data'][trd_day - 1][ticker]['price']
    price = prior_price(state, ticker, trd_day)

    # get shares to sell
    txt = "How many shares would you like to sell: "
    while True:
        shares = input(txt).strip()
        if shares == '': return False

        # make sure we have enough shares to sell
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

    # generate SELL ticker and BUY $$$$ transactions
    # The mirror image of buy(): selling stock means we "buy" cash.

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
    # after every transactions we need to save pems.json
    save_pems(state)
    update_holdings(state)
    pause(5)
    return True


def adv_trd_day(state):
    '''
    Move the simulation forward one trading day.

    The trading day is shared by every client, so it lives in its own file,
    trd_day.json, not inside any client. You can only move forward:
    load_data() stops the program if any transaction is dated after the
    current trading day, so going back in time is not allowed.
    '''


    # The market data has 100 days (0 to 99), so day 99 is the last one.
    if state['trd_day'] >= 99:
        print('Your Simulation has ended')
        pause(2)
        return False

    state['trd_day'] += 1

    DATA = (Path(__file__).parent.parent / "data").resolve()
    with open(DATA / "trd_day.json", "w", encoding="utf-8") as file:
        json.dump(state['trd_day'],file)

    # A new day may bring dividends or splits, so recompute everything.
    rebuild_holdings(state)
    print(f"Trade day is now {state['trd_day']}")
    pause(2)
    return False


def update_holdings(state):
    '''
    Apply ONE new transaction (the last one in the list) to today's holdings.

    Why have this AND rebuild_holdings?
    - rebuild_holdings replays every transaction from day 1. It is the
      reliable way to get holdings, and we use it when a client is selected
      and when the day advances.
    - update_holdings is a shortcut used right after the user enters a
      trade. The trade only changes today's holdings, so we just apply it
      to today instead of replaying everything.
    Both use the same rules for BUY/SELL/CONTRIBUTION/WITHDRAWAL, so they
    always agree.
    '''

    positions = state['holdings']
    client_idx = state['client_idx']
    # A brand-new client (see create_client): start today's holdings as a
    # copy of yesterday's (or empty), then stop.
    if state['advance']:
        positions[state['trd_day']] = deepcopy(positions.get(state['trd_day'] - 1, {}))
        state['advance'] = False
        return

    client = state['clients'][client_idx]
    transactions = client['transactions']
    transaction = transactions[-1]     # [-1] is the last item in a list
    trd_day = state['trd_day']
    ticker = transaction['ticker']

    # If this is the first time we hold this ticker, start an empty position.
    positions[trd_day][ticker] = positions[trd_day].get(ticker,{'shares':0,'total_cost':0})

    # Average cost accounting:
    # - a purchase adds its shares and what we paid for them
    # - a sale removes shares at the AVERAGE cost of the shares we hold, so
    #   the cost per share of what's left doesn't change
    if transaction['trans_type'] in ['CONTRIBUTION', 'BUY']:
        positions[trd_day][ticker]['shares'] +=  transaction['shares']
        positions[trd_day][ticker]['total_cost'] += transaction['shares'] * transaction['cps']

    elif transaction['trans_type'] in ['WITHDRAWAL', 'SELL']:
        avg_price = positions[trd_day][ticker]['total_cost'] / positions[trd_day][ticker]['shares']
        positions[trd_day][ticker]['shares'] -=  transaction['shares']
        positions[trd_day][ticker]['total_cost'] -= transaction['shares'] * avg_price

    # Floats aren't exact: 0.1 + 0.2 is 0.30000000000000004 in Python.
    # So we round before comparing to 0. A stock position with 0 shares is
    # removed; cash always stays, set to exactly 0.
    if round(positions[trd_day][ticker]['shares'], 2) == 0:
       if ticker == '$$$$':
           positions[trd_day][ticker]['total_cost'] = 0   # clear float residue
           positions[trd_day][ticker]['shares'] = 0
       else:
           del positions[trd_day][ticker]



def rebuild_holdings(state):
    '''
    Recompute the selected client's holdings for every day, from day 1 to
    today, by replaying their transactions and applying corporate actions.

    Result:
      state['holdings']     {day: {ticker: {'shares': ..., 'total_cost': ...}}}
                            one snapshot of the holdings for each day
      state['corp_actions'] a list of the dividends and splits we applied,
                            in the same layout as transactions

    ORDER WITHIN EACH DAY
      1. Start with a copy of yesterday's holdings.
      2. Apply today's corporate actions (they happen at the opening).
      3. Apply today's transactions (trades the user entered).
    Corporate actions come first because a stock that splits today is
    already split before anyone trades it today.

    WHY corp_actions IS STORED IN state, NOT IN THE CLIENT
      state['clients'] is part of state['pems'], which save_pems writes to
      pems.json. If we put corp_actions inside the client, they would be
      saved, and the next rebuild would apply them a second time (double
      counting). Keeping them in state means they live only in memory and
      are rebuilt from scratch each time.
    '''
    client = state['clients'][state['client_idx']]
    transactions = client['transactions']
    # Start with an empty list every rebuild. corp_actions is a second name
    # for the same list, so appending to corp_actions fills state['corp_actions'].
    state['corp_actions'] = []
    corp_actions = state['corp_actions']

    # Day 0 is the starting point: the client holds nothing.
    state['holdings'] = {0: {}}
    state['advance'] = False

    for day in range(1, state['trd_day'] + 1):
        # deepcopy vs copy:
        # holdings for a day is a dict of dicts, e.g.
        #     {'$$$$': {'shares': 500, 'total_cost': 500}, 'NOW': {...}}
        # copy() would make a new outer dict, but the inner dicts would still
        # be SHARED with yesterday. Changing today's NOW shares would then
        # also change yesterday's. deepcopy() copies the inner dicts too, so
        # each day's snapshot is completely independent.
        state['holdings'][day] = deepcopy(state['holdings'][day - 1])

        # apply corporate actions
        cur_market_data = state['market_data'][day]
        # holdings is a shorter name for today's dict, not a copy.
        # Changes to holdings change state['holdings'][day].
        holdings = state['holdings'][day]

        # Why list(holdings)?
        # Python does not allow adding or removing keys in a dictionary while
        # you loop over it; it raises
        #     RuntimeError: dictionary changed size during iteration
        # Below we may delete a ticker (a split that leaves 0 whole shares).
        # list(holdings) makes a separate list of the keys BEFORE the loop
        # starts, so we loop over that list and are free to change holdings.
        for ticker in list(holdings):
            if ticker != '$$$$':        # cash has no corporate actions
                ticker_data = cur_market_data[ticker]

                # ---- DIVIDEND ----
                # The client receives (dividend per share) x (shares held) in cash.
                # We pay the dividend BEFORE the split, on the shares the
                # client held before today.
                if ticker_data['div'] != 0:
                    # create cash transactions
                    cash_div = ticker_data['div'] * holdings[ticker]['shares']
                    # Same layout as a transaction, so the report can print
                    # both kinds of record the same way. The id starts with
                    # 'CA' so it can never be confused with a real
                    # transaction id.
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

                # ---- SPLIT ----
                # A split changes the number of shares, not what the position
                # is worth. In a 5-for-1 split, split_out = 5 and split_in = 1:
                # every 1 share becomes 5, and each share is worth 1/5 as much.
                # When split_out == split_in (1 and 1) there is no split.
                # This is a separate `if`, not `elif`, because a stock can pay
                # a dividend AND split on the same day.
                cash_in_lieu = 0
                if ticker_data['split_in'] != ticker_data['split_out']:
                    shares = holdings[ticker]['shares']
                    split_shares = holdings[ticker]['shares'] * ticker_data['split_out'] / ticker_data['split_in']

                    # CASH IN LIEU
                    # Some splits produce a fraction of a share. For example,
                    # a 1.01 split of 37 shares gives 37.37 shares. We only
                    # hold whole shares, so the client keeps 37 shares and is
                    # paid cash for the 0.37 share ("cash in lieu" means
                    # "cash instead of shares").
                    if split_shares != int(split_shares):     # int() drops the fraction
                        frac_shares = split_shares - int(split_shares)

                        # Cost basis: the fraction we gave up takes its share
                        # of the cost with it. Cost per share is
                        # total_cost / split_shares, and we keep int(split_shares)
                        # of them. No price is needed for this step.
                        holdings[ticker]['total_cost'] = (holdings[ticker]['total_cost'] / split_shares) * int(split_shares)

                        # Cash: the fraction is paid at what one NEW
                        # (post-split) share is worth today, which is exactly
                        # what prior_price calculates.
                        cash_in_lieu = round(frac_shares * prior_price(state, ticker, day), 2)
                        holdings['$$$$']['shares'] += cash_in_lieu
                        holdings['$$$$']['total_cost'] += cash_in_lieu

                    # One SPLIT record shows both the split (shares_before,
                    # shares_after) and the cash in lieu (tot_cst, 0 if none).
                    # total_cost is otherwise unchanged by a split: the client
                    # paid the same total amount, it's just spread over more
                    # (or fewer) shares.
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

                    # If the split leaves less than one whole share, the
                    # client no longer holds the stock. This delete is safe
                    # only because we are looping over list(holdings).
                    if int(split_shares) == 0:
                        del holdings[ticker]
                    else:
                        holdings[ticker]['shares'] = int(split_shares)




        #pp(state['market_data'][87]['NOW'])
        




        # Now apply the user's trades for this day. This uses the same rules
        # as update_holdings; see the comments there for average cost and
        # rounding.
        for transaction in transactions:
            if transaction['trd_day'] != day:
                continue        # skip transactions from other days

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

    WHY WE NEED THIS
    Trades on a given day use the previous day's closing price. Normally
    that's fine. But suppose NOW closes at $782.40 on day 86 and splits
    5-for-1 at the opening of day 87. On day 87 the client holds 5 times as
    many shares, and each share is worth about 782.40 / 5 = $156.48. If we
    let someone buy on day 87 at $782.40, they would pay 5 times too much.

    A dividend works the same way. The day-86 close includes the dividend.
    If the dividend is paid at the opening of day 87, a share bought on
    day 87 no longer comes with it, so we subtract it from the price.

    On a day with no corporate action, div is 0 and the split ratio is 1/1,
    so this returns the previous close unchanged.

    WHY A FUNCTION
    buy(), sell() and the cash-in-lieu calculation in rebuild_holdings all
    need this price. Writing it once means there is only one place to get
    it right, and one place to fix if it's ever wrong.
    '''
    close = state['market_data'][day - 1][ticker]['price']   # yesterday's close
    today = state['market_data'][day][ticker]                # today's corporate actions

    price = close - today['div']                             # ex-dividend
    price = price * today['split_in'] / today['split_out']   # post-split
    return round(price, 2)





# TODO update as needed
# The dispatch table.
# menus.json can only store text, so each menu option names its action as a
# string, like "buy". load_data() uses this dictionary to swap each string
# for the actual function, so the menu system can call option["action"](state)
# without knowing which function it is.
# To add a new action: write the function above, then add it here and in
# menus.json.
actions = {
    "select_client": select_client,
    "create_client": create_client,
    "contribution": contribution,
    "withdrawal": withdrawal,
    "buy": buy,
    "sell": sell,
    "adv_trd_day": adv_trd_day
}