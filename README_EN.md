# Bitget REST API Bot Test

> Example bot for trading Bitget futures using the REST API V2, without any external SDK. It allows you to open positions, set TP/SL, check balances, and manage orders in a transparent and educational way.

---

## Requirements
- Python 3.8+
- Only the `requests` library is required (automatically installed when running the test script)

## Automatic Installation
When you run `test_simple_bitget.py`, all required dependencies from `requirements.txt` will be installed automatically.

## Main Files
- `bitget_rest_api.py`: Direct client for Bitget REST API V2. Implements all logic for communication, signing, order management, TP/SL, balance queries, and account configuration.
- `test_simple_bitget.py`: Example script to open a position, set TP/SL, and close if needed. Automatically installs dependencies.
- `config_bitget.json`: Configuration file with your credentials and trading parameters.
- `utils.py`: Utility for secure logging.

## Configuration
Edit the `config_bitget.json` file with your data:
```json
{
  "testnet": false,
  "symbol": "BTCUSDT",
  "capital_settings": {
    "initial_capital": 10,
    "leverage": 2
  },
  "api_credentials": {
    "api_key": "YOUR_API_KEY",
    "api_secret": "YOUR_API_SECRET",
    "passphrase": "YOUR_PASSPHRASE"
  }
}
```
- `testnet`: Use `true` to trade on testnet (Bitget uses the same endpoint, but requires testnet credentials).
- `symbol`: Trading pair (e.g., BTCUSDT).
- `initial_capital`: Initial capital in USDT for the trade.
- `leverage`: Desired leverage.
- `api_credentials`: Your Bitget API credentials.

## Bot Trading Flow
1. **Dependency installation**: The script automatically installs what is needed.
2. **Configuration loading**: Reads parameters and credentials from `config_bitget.json`.
3. **Balance query**: Shows available balance for the configured pair and product.
4. **Market price fetch**: Gets the latest price for the configured symbol.
5. **Position size calculation**: Calculates contract size based on capital and current price.
6. **LIMIT IOC order placement**: Opens the position with the configured parameters.
7. **TP/SL placement**: Attempts to set Take Profit and Stop Loss using official endpoints.
8. **Position close**: If TP/SL cannot be set, tries to close the position automatically.

## REST Endpoints
The `bitget_rest_api.py` client communicates directly with the following official Bitget endpoints (API V2):

| Python Method                | Bitget REST Endpoint                                 | Brief Description                                 |
|------------------------------|-----------------------------------------------------|---------------------------------------------------|
| place_order                  | /api/v2/mix/order/place-order                       | Places a LIMIT/IOC order                          |
| place_tpsl / place_pos_tpsl  | /api/v2/mix/order/place-tpsl / place-pos-tpsl       | Sets TP/SL on open positions                      |
| get_account_balance          | /api/v2/mix/account/accounts                        | Queries account balance                           |
| get_market_ticker            | /api/v2/mix/market/ticker                           | Gets market price                                 |
| get_position                 | /api/v2/mix/position/single-position                | Queries current position                          |
| close_position               | /api/v2/mix/order/close-positions                   | Closes open position                              |
| set_leverage                 | /api/v2/mix/account/set-leverage                    | Sets leverage                                     |
| set_position_mode            | /api/v2/mix/account/set-position-mode               | Changes position mode (one_way/hedge)             |
| set_margin_mode              | /api/v2/mix/account/set-margin-mode                 | Changes margin mode (isolated/cross)              |
| cancel_order                 | /api/v2/mix/order/cancel-order                      | Cancels a specific order                          |
| cancel_all_orders            | /api/v2/mix/order/cancel-symbol-orders              | Cancels all open orders                           |
| get_order_detail             | /api/v2/mix/order/detail                            | Gets order details                                |
| get_pending_orders           | /api/v2/mix/order/open-orders                       | Queries pending orders                            |
| get_order_fills              | /api/v2/mix/order/fills                             | Gets order fills                                  |
| get_contract_config          | /api/v2/mix/market/contract-config                  | Gets contract configuration                       |
| get_pending_trigger_orders   | /api/v2/mix/order/trigger-open-plan-order           | Queries pending TP/SL triggers                    |
| cancel_trigger_order         | /api/v2/mix/order/cancel-plan-order                 | Cancels TP/SL trigger                             |
| get_trigger_order_history    | /api/v2/mix/order/plan-orders-history               | Gets TP/SL trigger history                        |
| validate_tpsl_confirmed      | /api/v2/mix/order/orders-plan-pending               | Validates that TP/SL are active                   |
| cancel_all_position_tpsl     | /api/v2/mix/order/cancel-plan-order                 | Cancels all TP/SL for a position                  |

## Client Features (bitget_rest_api.py)
- Manual request signing according to Bitget V2 official specification
- Secure and detailed logging (masks sensitive data)
- Error handling and automatic retries
- Persistent TP/SL placement and validation logic
- Dynamic configuration of leverage, margin mode, and position mode
- Queries for balances, positions, orders, and fills
- Automatic position closing in case of error
- Bulk cancellation of orders and triggers

## Usage
1. Edit `config_bitget.json` with your data.
2. Run the script:
   ```bash
   python test_simple_bitget.py
   ```
3. The script will install dependencies, show your balance, and ask for trade direction (`buy` for LONG, `sell` for SHORT).
4. It will place the order, TP, and SL automatically. If TP/SL fails, it will try to close the position.

## Security
- Credentials are read from `config_bitget.json` (no environment variables used).
- Console logs mask sensitive data.

## Customization
You can modify the test script to trade other symbols, change TP/SL logic, or integrate with other systems. The bitget_rest_api.py client is modular and can be used in other projects.

## Support & Questions
This bot is for educational purposes only. For questions about the Bitget API, see the [official documentation](https://www.bitget.com/api-doc/contract/intro).

---
Ready to trade on Bitget simply, transparently, and professionally!
