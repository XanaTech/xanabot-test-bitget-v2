import json
import os
import sys
import subprocess
from bitget_rest_api import BitgetRestAPI

# Instalación automática de dependencias
def instalar_dependencias():
    req_file = 'requirements.txt'
    if os.path.exists(req_file):
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req_file])
        except Exception as e:
            print(f"Error instalando dependencias: {e}")
            exit(1)

instalar_dependencias()

# Cargar configuración local
with open('config_bitget.json', 'r') as f:
    config = json.load(f)

api_key = config['api_credentials']['api_key']
api_secret = config['api_credentials']['api_secret']
passphrase = config['api_credentials']['passphrase']
testnet = config.get('testnet', False)
symbol = config['symbol']
product_type = 'USDT-FUTURES'
margin_coin = 'USDT'

# Inicializar cliente API
client = BitgetRestAPI(api_key, api_secret, passphrase, use_testnet=testnet)

# Mostrar balance
balance_resp = client.get_account_balance(symbol, product_type, margin_coin)
print('Balance:', json.dumps(balance_resp, indent=2))

# Obtener precio de mercado (ticker)
def get_market_price():
    ticker = client._request('GET', f'/api/v2/mix/market/ticker', params={'symbol': symbol, 'productType': product_type})
    return float(ticker.get('data', {}).get('last', 0))

price = get_market_price()
if price <= 0:
    print('No se pudo obtener el precio de mercado.')
    exit(1)

# Parámetros de la orden
size_usdt = config['capital_settings']['initial_capital']
leverage = config['capital_settings']['leverage']
side = input('Dirección (buy=LONG, sell=SHORT): ').strip().lower()
if side not in ['buy', 'sell']:
    print('Dirección inválida, usando buy (LONG)')
    side = 'buy'

# Calcular tamaño en contratos (BTC)
qty = round(size_usdt / price, 4)

# Calcular TP/SL a 1%
if side == 'buy':
    sl = round(price * 0.99, 2)
    tp = round(price * 1.01, 2)
else:
    sl = round(price * 1.01, 2)
    tp = round(price * 0.99, 2)

# Colocar orden LIMIT IOC
order_params = {
    'symbol': symbol,
    'productType': product_type,
    'marginCoin': margin_coin,
    'marginMode': 'isolated',
    'clientOid': f'test-{os.urandom(4).hex()}',
    'side': side,
    'orderType': 'limit',
    'force': 'ioc',
    'price': str(price),
    'size': str(qty)
}
order_resp = client.place_order(order_params)
print('Respuesta de orden:', json.dumps(order_resp, indent=2))

if not client._is_success(order_resp) or not order_resp.get('data'):
    print('No se pudo abrir la posición.')
    exit(1)

# Intentar colocar TP/SL
hold_side = 'long' if side == 'buy' else 'short'
tpsl_resp = client.place_tpsl(symbol, hold_side, stop_loss_price=sl, take_profit_price=tp, product_type=product_type, margin_coin=margin_coin)
print('Respuesta TP/SL:', json.dumps(tpsl_resp, indent=2))

if not client._is_success(tpsl_resp):
    print('No se pudo colocar TP/SL, intentando cerrar la posición...')
    # Intentar cerrar la posición de inmediato
    # (En Bitget, se debe colocar una orden opuesta para cerrar)
    close_side = 'sell' if side == 'buy' else 'buy'
    close_params = order_params.copy()
    close_params['side'] = close_side
    close_params['clientOid'] = f'close-{os.urandom(4).hex()}'
    close_resp = client.place_order(close_params)
    print('Respuesta cierre:', json.dumps(close_resp, indent=2))
else:
    print('TP/SL colocados correctamente.')
