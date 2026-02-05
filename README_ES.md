# Bitget REST API Bot Test

> Bot de ejemplo para operar futuros en Bitget usando la API REST V2, sin SDK externo. Permite abrir posiciones, colocar TP/SL, consultar balances y gestionar órdenes de forma transparente y didáctica.

---

## Requisitos
- Python 3.8+
- Solo se requiere la librería `requests` (se instala automáticamente al ejecutar el test)

## Instalación automática
Al ejecutar `test_simple_bitget.py`, se instalarán automáticamente las dependencias necesarias desde `requirements.txt`.

## Archivos principales
- `bitget_rest_api.py`: Cliente directo para Bitget REST API V2. Implementa toda la lógica de comunicación, firma y gestión de órdenes, TP/SL, consulta de balances y configuración de cuenta.
- `test_simple_bitget.py`: Script de ejemplo para abrir una posición, colocar TP/SL y cerrar si es necesario. Instala dependencias automáticamente.
- `config_bitget.json`: Archivo de configuración con tus credenciales y parámetros de operación.
- `utils.py`: Utilidad para logging seguro.

## Configuración
Edita el archivo `config_bitget.json` con tus datos:
```json
{
  "testnet": false,
  "symbol": "BTCUSDT",
  "capital_settings": {
    "initial_capital": 10,
    "leverage": 2
  },
  "api_credentials": {
    "api_key": "TU_API_KEY",
    "api_secret": "TU_API_SECRET",
    "passphrase": "TU_PASSPHRASE"
  }
}
```
- `testnet`: Usa `true` para operar en testnet (Bitget usa el mismo endpoint, pero requiere credenciales de testnet).
- `symbol`: Par de trading (ejemplo: BTCUSDT).
- `initial_capital`: Capital inicial en USDT para la operación.
- `leverage`: Apalancamiento deseado.
- `api_credentials`: Tus credenciales de API Bitget.

## Flujo de trading del bot
1. **Instalación de dependencias**: El script instala automáticamente lo necesario.
2. **Carga de configuración**: Lee los parámetros y credenciales desde `config_bitget.json`.
3. **Consulta de balance**: Muestra el balance disponible en el par y producto configurado.
4. **Obtención de precio de mercado**: Consulta el último precio del símbolo configurado.
5. **Cálculo de tamaño de posición**: Calcula el tamaño en contratos según el capital y precio actual.
6. **Colocación de orden LIMIT IOC**: Abre la posición con los parámetros configurados.
7. **Colocación de TP/SL**: Intenta colocar Take Profit y Stop Loss usando los endpoints oficiales.
8. **Cierre de posición**: Si no se logra colocar TP/SL, intenta cerrar la posición automáticamente.

## Endpoints REST 
El cliente `bitget_rest_api.py` implementa comunicación directa con los siguientes endpoints oficiales de Bitget (API V2):

| Método Python                | Endpoint REST Bitget                                 | Descripción breve                                 |
|------------------------------|-----------------------------------------------------|---------------------------------------------------|
| place_order                  | /api/v2/mix/order/place-order                       | Coloca una orden LIMIT/IOC                        |
| place_tpsl / place_pos_tpsl  | /api/v2/mix/order/place-tpsl / place-pos-tpsl       | Coloca TP/SL en posiciones abiertas               |
| get_account_balance          | /api/v2/mix/account/accounts                        | Consulta balance de cuenta                        |
| get_market_ticker            | /api/v2/mix/market/ticker                           | Consulta precio de mercado                        |
| get_position                 | /api/v2/mix/position/single-position                | Consulta posición actual                          |
| close_position               | /api/v2/mix/order/close-positions                   | Cierra posición abierta                           |
| set_leverage                 | /api/v2/mix/account/set-leverage                    | Configura apalancamiento                          |
| set_position_mode            | /api/v2/mix/account/set-position-mode               | Cambia modo de posición (one_way/hedge)           |
| set_margin_mode              | /api/v2/mix/account/set-margin-mode                 | Cambia modo de margen (isolated/cross)            |
| cancel_order                 | /api/v2/mix/order/cancel-order                      | Cancela orden específica                          |
| cancel_all_orders            | /api/v2/mix/order/cancel-symbol-orders              | Cancela todas las órdenes abiertas                |
| get_order_detail             | /api/v2/mix/order/detail                            | Consulta detalles de una orden                    |
| get_pending_orders           | /api/v2/mix/order/open-orders                       | Consulta órdenes pendientes                       |
| get_order_fills              | /api/v2/mix/order/fills                             | Consulta fills de órdenes                         |
| get_contract_config          | /api/v2/mix/market/contract-config                  | Consulta configuración del contrato               |
| get_pending_trigger_orders   | /api/v2/mix/order/trigger-open-plan-order           | Consulta triggers TP/SL pendientes                |
| cancel_trigger_order         | /api/v2/mix/order/cancel-plan-order                 | Cancela trigger TP/SL                             |
| get_trigger_order_history    | /api/v2/mix/order/plan-orders-history               | Consulta historial de triggers TP/SL              |
| validate_tpsl_confirmed      | /api/v2/mix/order/orders-plan-pending               | Valida que TP/SL estén activos                    |
| cancel_all_position_tpsl     | /api/v2/mix/order/cancel-plan-order                 | Cancela todos los TP/SL de una posición           |


## Funcionalidades del cliente bitget_rest_api.py
El cliente implementa:
- Firma manual de requests según especificación oficial Bitget V2
- Logging seguro y detallado (enmascara datos sensibles)
- Manejo de errores y reintentos automáticos
- Colocación y validación de TP/SL con lógica persistente
- Configuración dinámica de apalancamiento, modo de margen y modo de posición
- Consulta de balances, posiciones, órdenes y fills
- Cierre automático de posiciones en caso de error
- Cancelación masiva de órdenes y triggers

## Ejecución
1. Edita `config_bitget.json` con tus datos.
2. Ejecuta el script:
   ```bash
   python test_simple_bitget.py
   ```
3. El script instalará dependencias, mostrará tu balance y te pedirá la dirección de la operación (`buy` para LONG, `sell` para SHORT).
4. Colocará la orden, TP y SL automáticamente. Si falla el TP/SL, intentará cerrar la posición.

## Seguridad
- Las credenciales se leen desde `config_bitget.json` (no se usan variables de entorno).
- Los logs en consola enmascaran datos sensibles.

## Personalización
Puedes modificar el script de test para operar otros símbolos, cambiar la lógica de TP/SL, o integrar con otros sistemas. El cliente bitget_rest_api.py es modular y puede usarse en otros proyectos.

## Soporte y dudas
Este bot es solo un ejemplo educativo. Para dudas sobre la API de Bitget, consulta la [documentación oficial](https://www.bitget.com/api-doc/contract/intro).

---
¡Listo para operar en Bitget de forma simple, transparente y profesional!
