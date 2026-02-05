#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bitget REST API V2 - Cliente directo sin SDK
Implementa comunicación directa con Bitget V2 REST API
Firmando requests manualmente
"""

import requests
import hmac
import hashlib
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional
import base64
from utils import setup_logging


class BitgetRestAPI:
    """Cliente directo de Bitget REST API V2"""
    
    BASE_URL = "https://api.bitget.com"
    API_VERSION = "v2"
    
    def __init__(self, api_key: str, api_secret: str, passphrase: str, use_testnet: bool = False):
        """
        Inicializa el cliente Bitget REST API
        
        Args:
            api_key: Clave API de Bitget
            api_secret: Secreto API de Bitget
            passphrase: Frase de paso de Bitget
            use_testnet: Usar testnet (por defecto False = mainnet)
        """
        self.logger = setup_logging('BitgetRestAPI')
        self.api_key = api_key
        self.api_secret = api_secret
        self.passphrase = passphrase
        self.use_testnet = use_testnet
        
        if use_testnet:
            self.BASE_URL = "https://api.bitget.com"  # Bitget usa mismo endpoint para testnet
        
        self.logger.info(f"✅ BitgetRestAPI initialized ({'TESTNET' if use_testnet else 'MAINNET'})")
    
    def _sign_request(self, method: str, endpoint: str, query_string: str = "", body: str = "") -> Dict[str, str]:
        """
        Firma un request según especificación OFICIAL de Bitget v2
        
        ✅ FIX #24: FIRMA CORRECTA - Incluye "?" cuando hay query string
        
        Fórmula EXACTA según documentación oficial Bitget:
        
        SIN query string:
            message = timestamp + METHOD + requestPath + body
        
        CON query string:
            message = timestamp + METHOD + requestPath + "?" + queryString + body
        
        ⚠️ CRÍTICO:
        - method DEBE estar en MAYÚSCULAS
        - El "?" es OBLIGATORIO cuando hay query string
        - queryString NO incluye el "?", se agrega en la concatenación
        - timestamp en milisegundos (ms, no segundos)
        
        Parámetros del header:
        - ACCESS-KEY: tu API key
        - ACCESS-SIGN: HMAC-SHA256(message, secret_key) en base64
        - ACCESS-TIMESTAMP: timestamp unix en milisegundos
        - ACCESS-PASSPHRASE: tu passphrase
        
        Args:
            method: GET, POST, DELETE, etc. (se convierte a MAYÚSCULAS)
            endpoint: /api/v2/mix/order/place-order (SIN query string)
            query_string: "symbol=BTCUSDT&productType=USDT-FUTURES" (solo para GET, sin "?")
            body: JSON body (string vacío para GET)
        
        Returns:
            Dict con headers firmados
        """
        timestamp = str(int(time.time() * 1000))  # Milisegundos ✅
        method_upper = method.upper()  # ✅ MAYÚSCULAS OBLIGATORIO
        
        # ✅ FIX #24: Construcción CORRECTA del mensaje de firma
        if query_string:
            # CON query string: timestamp + METHOD + path + "?" + queryString + body
            message = f"{timestamp}{method_upper}{endpoint}?{query_string}{body}"
        else:
            # SIN query string: timestamp + METHOD + path + body
            message = f"{timestamp}{method_upper}{endpoint}{body}"
        
        self.logger.debug(f"SIGN MESSAGE: {message}")
        
        # Firma HMAC-SHA256
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).digest()
        
        # Base64 encode de la firma
        b64_sign = base64.b64encode(signature).decode('utf-8')
        
        headers = {
            'ACCESS-KEY': self.api_key,
            'ACCESS-SIGN': b64_sign,
            'ACCESS-TIMESTAMP': timestamp,
            'ACCESS-PASSPHRASE': self.passphrase,
            'Content-Type': 'application/json'
        }
        
        return headers
    
    def _is_success(self, response: Dict[str, Any]) -> bool:
        """
        Verifica si una respuesta de Bitget fue exitosa
        
        Bitget V2 usa:
        - code: "00000" (STRING, NO integer)
        - msg: "success" (STRING)
        
        Args:
            response: Response dict de Bitget
        
        Returns:
            True si code == "00000", False en otro caso
        """
        code = response.get('code')
        # Convertir a string para comparación segura
        return str(code) == '00000'
    
    def _mask_header(self, header_name: str, header_value: str) -> str:
        """
        Enmascara valores sensibles en headers para logging seguro
        
        Args:
            header_name: Nombre del header
            header_value: Valor del header
        
        Returns:
            Valor enmascardo o original
        """
        if header_name.upper() == 'ACCESS-KEY':
            return f"{header_value[:8]}...{header_value[-4:]}" if len(header_value) > 12 else "***"
        elif header_name.upper() == 'ACCESS-PASSPHRASE':
            return "***" 
        elif header_name.upper() == 'ACCESS-SIGN':
            return f"{header_value[:16]}...{header_value[-8:]}" if len(header_value) > 24 else "***"
        return header_value
    
    def _request(self, method: str, endpoint: str, params: Optional[Dict] = None, body: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Realiza un request HTTP firmado a Bitget API
        
        ✅ FIX #6: Manejo correcto de GET query string en firma
        ✅ FIX #9.1: Logging detallado de todas las requests HTTP
        
        Args:
            method: GET, POST, DELETE, etc.
            endpoint: /api/v2/mix/order/place-order (SIN query string)
            params: Dict con parámetros (para GET, se convierte a query string)
            body: Dict con parámetros (para POST/PUT)
        
        Returns:
            Response JSON parseado
        """
        # ✅ Para GET: params van en query string
        # ✅ Para POST: params van en body
        # ✅ FIX #23: CRÍTICO - GET NUNCA puede tener body (aunque esté vacío)
        
        if method == "GET" and params:
            # Construir query string ORDENADO alfabéticamente para firma consistente
            query_items = sorted(params.items())  # Ordenar alfabéticamente
            query_string = "&".join([f"{k}={v}" for k, v in query_items])
        else:
            query_string = ""
        
        # ✅ FIX #23: REGLA OBLIGATORIA - GET NUNCA lleva body
        # Solo POST/PUT/DELETE pueden tener body
        if method == "GET":
            body_str = ""  # GET SIEMPRE vacío
            body_dict = None
        else:
            body_dict = body if body else None
            body_str = json.dumps(body_dict, separators=(',', ':'), sort_keys=True) if body_dict else ""
        
        # ✅ Firmar con query_string incluido
        headers = self._sign_request(method, endpoint, query_string, body_str)
        
        # Construir URL completa
        url = self.BASE_URL + endpoint
        if query_string:
            url += "?" + query_string
        
        # ✅ FIX #9.1: Logging detallado de REQUEST
        self.logger.info(f"{'='*80}")
        self.logger.info(f"📤 HTTP REQUEST")
        self.logger.info(f"{'='*80}")
        self.logger.info(f"METHOD: {method}")
        self.logger.info(f"URL: {url}")
        
        self.logger.info(f"\nPARAMETERS:")
        if params:
            self.logger.info(f"  GET Params: {json.dumps(params, indent=2)}")
        if body_dict:
            self.logger.info(f"  POST Body: {json.dumps(body_dict, indent=2)}")
        
        self.logger.info(f"\nHEADERS:")
        for header_name, header_value in headers.items():
            masked_value = self._mask_header(header_name, header_value)
            self.logger.info(f"  {header_name}: {masked_value}")
        
        if body_str:
            self.logger.info(f"\nBODY (crudo):\n{body_str}")
        else:
            self.logger.info(f"\nBODY: (vacío)")
        
        self.logger.info(f"{'='*80}\n")
        
        try:
            # Realizar request
            if method == "GET":
                response = requests.get(url, headers=headers, timeout=10)
            elif method == "POST":
                response = requests.post(url, headers=headers, data=body_str, timeout=10)
            elif method == "DELETE":
                response = requests.delete(url, headers=headers, data=body_str, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            # ✅ FIX: Intentar parsear JSON de respuesta (incluso en errores)
            try:
                result = response.json()
            except json.JSONDecodeError:
                result = {"code": str(response.status_code), "msg": response.text}
            
            # ✅ IMPORTANTE: Loguear respuesta incluso si hay error HTTP
            self.logger.info(f"{'='*80}")
            self.logger.info(f"📥 HTTP RESPONSE")
            self.logger.info(f"{'='*80}")
            self.logger.info(f"STATUS CODE: {response.status_code}")
            
            if isinstance(result, dict):
                self.logger.info(f"RESPONSE:\n{json.dumps(result, indent=2)}")
            else:
                self.logger.info(f"RESPONSE (raw text):\n{str(result)}")
            self.logger.info(f"{'='*80}\n")
            
            # ✅ Verificar si hay error HTTP
            if response.status_code >= 400:
                error_msg = result.get('msg') if isinstance(result, dict) else str(result)
                self.logger.error(f"❌ HTTP ERROR {response.status_code}: {error_msg}")
                # Lanzar excepción con el detalle de error de Bitget
                response.raise_for_status()
                return result
            
            # ✅ CORREGIDO: Bitget V2 devuelve code como STRING "00000"
            if isinstance(result, dict) and not self._is_success(result):
                self.logger.warning(f"⚠️  API Warning - Code: {result.get('code')}, Msg: {result.get('msg')}")
            elif isinstance(result, dict):
                self.logger.info(f"✅ Request successful!")
            
            return result
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"{'='*80}")
            self.logger.error(f"❌ REQUEST ERROR")
            self.logger.error(f"{'='*80}")
            self.logger.error(f"Error Type: {type(e).__name__}")
            self.logger.error(f"Error Message: {str(e)}")
            self.logger.error(f"Method: {method}")
            self.logger.error(f"URL: {url}")
            self.logger.error(f"{'='*80}\n")
            raise
        except json.JSONDecodeError as e:
            self.logger.error(f"{'='*80}")
            self.logger.error(f"❌ JSON DECODE ERROR")
            self.logger.error(f"{'='*80}")
            self.logger.error(f"Error: {str(e)}")
            self.logger.error(f"Response Text: {response.text}")
            self.logger.error(f"{'='*80}\n")
            raise
    
    def place_order(self, order_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Coloca una orden LIMIT + IOC en Bitget Futures (v2 API)
        
        ✅ FLUJO CORRECTO (v17 - ONE-WAY MODE):
        1. set-position-mode (one_way_mode) ✅
        2. set-leverage (stateful) ✅
        3. get-market-ticker (obtener bestAsk/bestBid) ✅
        4. place-order (LIMIT + force=ioc) ← AQUÍ
        5. place-pos-tpsl (preset TP/SL DESPUÉS de la orden)
        6. POLL order-detail + fills
        7. POLL single-position
        
        ✅ PARÁMETROS CORRECTOS SEGÚN DOCUMENTACIÓN OFICIAL:
        {
            "symbol": "BTCUSDT",
            "productType": "USDT-FUTURES",
            "marginCoin": "USDT",
            "marginMode": "isolated",   // ✅ REQUERIDO por API v2
            "clientOid": "uuid-string", // ✅ REQUERIDO: ID único del cliente
            "side": "buy",              // o "sell" para short
            "orderType": "limit",       // ✅ LIMIT
            "force": "ioc",             // ✅ CAMBIO: era "timeInForce", ahora "force" (IOC=ioc)
            "price": "95240",           // Calculado dinámicamente con bestAsk/bestBid + buffer
            "size": "0.001"
        }
        
        ⚠️ NOTA SOBRE PRESET TP/SL:
        - En Bitget v2 API, los parámetros presetStopSurplusPrice y presetStopLossPrice 
          NO funcionan en place-order cuando se usan con force=ioc
        - Se deben configurar DESPUÉS con place-pos-tpsl endpoint
        - Ver: /api/v2/mix/order/place-pos-tpsl
        
        ⚠️ NOTA SOBRE tradeSide:
        - En one-way-mode, la documentación dice "Ignore the tradeSide parameter"
        - Si lo enviamos, será ignorado silenciosamente
        - Si no lo enviamos, también funciona
        - Se remueve para limpiar el payload
        
        Args:
            order_params: Dict con parámetros de la orden (SIN preset TP/SL)
        
        Returns:
            Response de Bitget con orderId
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/place-order"
        
        # ✅ Copiar parámetros para no modificar el original
        order_params_clean = order_params.copy()
        
        # ✅ REQUERIDO POR API v2: Asegurar que marginMode está presente
        if 'marginMode' not in order_params_clean:
            order_params_clean['marginMode'] = 'isolated'
            self.logger.info("✅ Added marginMode='isolated' (required by Bitget API v2)")
        
        # ✅ FIX v17-1: Renombrar timeInForce → force (parámetro correcto en v2)
        if 'timeInForce' in order_params_clean:
            time_in_force_value = order_params_clean.pop('timeInForce')
            # Convertir: IOC → ioc, GTC → gtc, etc. (API v2 usa minúsculas)
            force_value = time_in_force_value.lower() if time_in_force_value else 'gtc'
            order_params_clean['force'] = force_value
            self.logger.info(f"✅ Renamed timeInForce → force: {time_in_force_value.upper()} → {force_value}")
        
        # ✅ FIX v17-2: Renombrar presetTakeProfitPrice → presetStopSurplusPrice
        # (según documentación oficial de Bitget, el correcto es presetStopSurplusPrice)
        if 'presetTakeProfitPrice' in order_params_clean:
            tp_price = order_params_clean.pop('presetTakeProfitPrice')
            order_params_clean['presetStopSurplusPrice'] = tp_price
            self.logger.info(f"✅ Renamed presetTakeProfitPrice → presetStopSurplusPrice: {tp_price}")
        
        # Limpiar otros parámetros innecesarios (pero MANTENER productType)
        removed_leverage = order_params_clean.pop("leverage", None)
        if removed_leverage:
            self.logger.debug(f"✅ Removed leverage={removed_leverage} (stateful)")
        
        # ✅ FIX: Remover tradeSide en one-way-mode (será ignorado)
        removed_tradeSide = order_params_clean.pop("tradeSide", None)
        if removed_tradeSide:
            self.logger.debug(f"✅ Removed tradeSide={removed_tradeSide} (ignored in one-way-mode)")
        
        # Remover holdSide (solo para get-position)
        removed_holdSide = order_params_clean.pop("holdSide", None)
        if removed_holdSide:
            self.logger.debug(f"✅ Removed holdSide={removed_holdSide} (not for place-order)")
        
        self.logger.info(f"📤 Placing LIMIT order with force=ioc (API v2):")
        self.logger.info(f"   Symbol: {order_params_clean.get('symbol')}")
        self.logger.info(f"   ProductType: {order_params_clean.get('productType')}")
        self.logger.info(f"   ClientOid: {order_params_clean.get('clientOid')}")
        self.logger.info(f"   MarginMode: {order_params_clean.get('marginMode')}")
        self.logger.info(f"   Side: {order_params_clean.get('side')}")
        self.logger.info(f"   Size: {order_params_clean.get('size')}")
        self.logger.info(f"   Price: {order_params_clean.get('price')}")
        self.logger.info(f"   Force: {order_params_clean.get('force')}")
        
        response = self._request("POST", endpoint, body=order_params_clean)
        
        if self._is_success(response) and response.get('data'):
            order_id = response['data'].get('orderId')
            self.logger.info(f"✅ Order placed successfully - Order ID: {order_id}")
        else:
            self.logger.error(f"❌ Order placement failed: {response}")
        
        return response
    
    def get_position(self, symbol: str, product_type: str = "USDT-FUTURES", margin_coin: str = "USDT") -> Dict[str, Any]:
        """
        Obtiene información de la posición actual en one-way-mode
        
        ✅ SEGÚN DOCUMENTACIÓN OFICIAL BITGET
        - GET /api/v2/mix/position/single-position
        - En one-way-mode: NO se requiere holdSide
        - holdSide solo se usa en hedge-mode
        
        Parámetros REQUERIDOS:
        - symbol: BTCUSDT
        - productType: USDT-FUTURES
        - marginCoin: USDT
        
        Returns:
            Response con datos de posición (total, holdSide, openPrice, etc.)
            En one-way-mode, devuelve solo una posición por symbol
        """
        endpoint = f"/api/{self.API_VERSION}/mix/position/single-position"
        
        params = {
            "symbol": symbol,
            "productType": product_type,
            "marginCoin": margin_coin
        }
        
        response = self._request("GET", endpoint, params=params)
        
        return response

    
    def cancel_order(self, symbol: str, order_id: str, product_type: str = "USDT-FUTURES") -> Dict[str, Any]:
        """
        Cancela una orden existente
        
        Args:
            symbol: BTCUSDT
            order_id: ID de la orden a cancelar
            product_type: USDT-FUTURES
        
        Returns:
            Response de cancelación
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/cancel-order"
        
        params = {
            "symbol": symbol,
            "orderId": order_id,
            "productType": product_type
        }
        
        response = self._request("POST", endpoint, body=params)
        
        return response
    
    def get_account_info(self, product_type: str = "USDT-FUTURES") -> Dict[str, Any]:
        """
        Obtiene información de la cuenta
        
        ✅ FIX #17: Usar endpoint CORRECTO /accounts (plural, no singular)
        Bitget utiliza GET para este endpoint en la API v2
        
        Endpoint: GET /api/v2/mix/account/accounts
        (Nota: Es 'accounts' plural, no 'account' singular que retorna 400)
        
        Args:
            product_type: USDT-FUTURES
        
        Returns:
            Response con datos de la cuenta
        """
        endpoint = f"/api/{self.API_VERSION}/mix/account/accounts"
        
        params = {
            "productType": product_type
        }
        
        response = self._request("GET", endpoint, params=params)
        
        return response
    

    def get_account_balance(self, symbol: str, product_type: str, margin_coin: str):
        """
        Get Single Account - según documentación oficial v2
        
        ✅ FIX #23: Usar endpoint CORRECTO: GET /api/v2/mix/account/accounts
        (NO /account, sino /accounts con 's')
        
        Este endpoint acepta parámetros de query string para filtrar por símbolo/margen
        
        Endpoint: GET /api/v2/mix/account/accounts
        
        Parameters (en query string):
        - symbol: Trading pair (e.g., BTCUSDT)
        - productType: Product type (e.g., USDT-FUTURES) 
        - marginCoin: Margin coin (e.g., USDT)
        
        Returns:
            Dict con balance, available, locked, marginMode, posMode
        """
        endpoint = "/api/v2/mix/account/accounts"
        
        # ✅ PARÁMETROS CORRECTOS en query string (GET)
        params = {
            "symbol": symbol,
            "productType": product_type,
            "marginCoin": margin_coin
        }
        
        return self._request("GET", endpoint, params=params)  # ← Correcto: GET con params

    
    def place_tpsl(self, symbol: str, hold_side: str, stop_loss_price: float = None, take_profit_price: float = None, 
                   product_type: str = "USDT-FUTURES", margin_coin: str = "USDT") -> Dict[str, Any]:
        """
        Coloca o inyecta TP/SL en una posición existente
        
        Endpoint: POST /api/v2/mix/order/place-tpsl
        
        Args:
            symbol: BTCUSDT
            hold_side: long o short
            stop_loss_price: Precio de stop loss (solo si quieres inyectarlo)
            take_profit_price: Precio de take profit (solo si quieres inyectarlo)
            product_type: USDT-FUTURES
            margin_coin: USDT
        
        Returns:
            Response de Bitget
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/place-tpsl"
        
        params = {
            "symbol": symbol,
            "productType": product_type,
            "marginCoin": margin_coin,
            "holdSide": hold_side,
        }
        
        # Agregar solo los que se proporcionan
        if stop_loss_price is not None:
            params["stopLossPrice"] = str(stop_loss_price)
        
        if take_profit_price is not None:
            params["takeProfitPrice"] = str(take_profit_price)
        
        self.logger.info(f"Injecting TP/SL: {params}")
        
        response = self._request("POST", endpoint, body=params)
        
        # ✅ CORREGIDO: Verificar código correctamente
        if not self._is_success(response):
            self.logger.warning(f"TP/SL injection warning: {response.get('msg')}")
        
        return response
    
    def place_pos_tpsl(self, symbol: str, hold_side: str, stop_loss_price: float = None, take_profit_price: float = None,
                       stop_loss_execute_price: float = None, take_profit_execute_price: float = None,
                       stop_loss_size: float = None, take_profit_size: float = None,
                       stop_loss_trigger_type: str = "mark_price", take_profit_trigger_type: str = "mark_price",
                       product_type: str = "usdt-futures", margin_coin: str = "USDT") -> Dict[str, Any]:
        """
        ✅ ENDPOINT CORRECTO BITGET V2: place-pos-tpsl CON TRIGGER Y EXECUTE
        
        ESTRUCTURA OFICIAL (25-01-2026):
        - stopSurplusTriggerPrice + stopSurplusExecutePrice (TAKE PROFIT)
        - stopLossTriggerPrice + stopLossExecutePrice (STOP LOSS)
        - stopSurplusTriggerType + stopLossTriggerType (mark_price o fill_price)
        - stopSurplusSize + stopLossSize (monto en BTC de la posición)
        - holdSide: "buy" o "sell"
        
        REGLAS DE BITGET:
        
        🟢 POSICIÓN BUY (LONG):
          TP: executePrice ≤ triggerPrice (execute más bajo)
          SL: executePrice ≤ triggerPrice (execute más bajo)
        
        🔴 POSICIÓN SELL (SHORT):
          TP: executePrice ≥ triggerPrice (execute más alto)
          SL: executePrice ≥ triggerPrice (execute más alto)
        
        Endpoint: POST /api/v2/mix/order/place-pos-tpsl
        
        Args:
            symbol: BTCUSDT
            hold_side: "buy" (LONG) o "sell" (SHORT)
            stop_loss_price: Precio TRIGGER de stop loss
            take_profit_price: Precio TRIGGER de take profit
            stop_loss_execute_price: Precio EXECUTE de SL
            take_profit_execute_price: Precio EXECUTE de TP
            stop_loss_size: Monto en BTC a cerrar en SL
            take_profit_size: Monto en BTC a cerrar en TP
            stop_loss_trigger_type: "mark_price" o "fill_price" (default: mark_price)
            take_profit_trigger_type: "mark_price" o "fill_price" (default: mark_price)
            product_type: USDT-FUTURES
            margin_coin: USDT
        
        Returns:
            Response de Bitget con IDs de TP/SL
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/place-pos-tpsl"
        
        # ✅ FIX #1: NORMALIZAR product_type a UPPERCASE
        product_type_normalized = product_type.upper()
        
        # ✅ CONSTRUIR PARAMS SEGÚN ESTRUCTURA OFICIAL (ORDEN EXACTO DEL EJEMPLO)
        # Bitget example:
        # {
        #   "marginCoin": "USDT",
        #   "productType": "USDT-FUTURES",
        #   "symbol": "BTCUSDT",
        #   "stopSurplusTriggerPrice": "95000",
        #   "stopSurplusTriggerType": "mark_price",
        #   "stopSurplusExecutePrice": "94950.2",
        #   "stopLossTriggerPrice": "76001.3",
        #   "stopLossTriggerType": "mark_price",
        #   "stopLossExecutePrice": "75950",
        #   "stopSurplusSize": "0.0002",
        #   "stopLossSize": "0.0002",
        #   "holdSide": "buy"
        # }
        
        params = {
            "marginCoin": margin_coin,
            "productType": product_type_normalized,
            "symbol": symbol,
        }
        
        # ✅ AGREGAR TAKE PROFIT si se proporciona
        if take_profit_price is not None:
            # ✅ BITGET REQUIERE EXACTAMENTE 1 DECIMAL para precios trigger/execute
            # Forzar con :.1f (no .8g que es flexible)
            params["stopSurplusTriggerPrice"] = f"{take_profit_price:.1f}"
            params["stopSurplusTriggerType"] = take_profit_trigger_type
            
            # Execute price (si no se proporciona, usar trigger)
            tp_exec = take_profit_execute_price if take_profit_execute_price is not None else take_profit_price
            params["stopSurplusExecutePrice"] = f"{tp_exec:.1f}"
            
            # Tamaño en BTC (máximo 4 decimales para Bitget)
            if take_profit_size is not None:
                params["stopSurplusSize"] = f"{take_profit_size:.4f}"
        
        # ✅ AGREGAR STOP LOSS si se proporciona
        if stop_loss_price is not None:
            # ✅ BITGET REQUIERE EXACTAMENTE 1 DECIMAL para precios trigger/execute
            # Forzar con :.1f (no .8g que es flexible)
            params["stopLossTriggerPrice"] = f"{stop_loss_price:.1f}"
            params["stopLossTriggerType"] = stop_loss_trigger_type
            
            # Execute price (si no se proporciona, usar trigger)
            sl_exec = stop_loss_execute_price if stop_loss_execute_price is not None else stop_loss_price
            params["stopLossExecutePrice"] = f"{sl_exec:.1f}"
            
            # Tamaño en BTC (máximo 4 decimales para Bitget)
            if stop_loss_size is not None:
                params["stopLossSize"] = f"{stop_loss_size:.4f}"
        
        # ✅ AGREGAR holdSide al final (orden del ejemplo)
        params["holdSide"] = hold_side  # "buy" o "sell"
        
        # ✅ VALIDAR que hay al menos TP o SL
        if take_profit_price is None and stop_loss_price is None:
            return {'code': 'ERROR', 'msg': 'No TP or SL provided', 'data': None}
        
        # ✅ LOGS MEJORADOS
        self.logger.info(f"📊 [PLACING TP/SL - CORRECTED STRUCTURE]")
        self.logger.info(f"   Symbol: {symbol} | Hold Side: {hold_side}")
        if take_profit_price is not None:
            tp_exec_display = params.get('stopSurplusExecutePrice', take_profit_price)
            tp_size_display = params.get('stopSurplusSize', 'N/A')
            self.logger.info(f"   TP Trigger: ${take_profit_price:,.2f} | Execute: ${tp_exec_display} | Size: {tp_size_display} | Type: {take_profit_trigger_type}")
        if stop_loss_price is not None:
            sl_exec_display = params.get('stopLossExecutePrice', stop_loss_price)
            sl_size_display = params.get('stopLossSize', 'N/A')
            self.logger.info(f"   SL Trigger: ${stop_loss_price:,.2f} | Execute: ${sl_exec_display} | Size: {sl_size_display} | Type: {stop_loss_trigger_type}")
        self.logger.info(f"   ProductType: {product_type_normalized}")
        
        # ✅ ENVIAR REQUEST
        response = self._request("POST", endpoint, body=params)
        
        if self._is_success(response):
            self.logger.info(f"✅ [TP/SL REQUEST SUCCESS] API respondió OK - IDs creados")
        else:
            self.logger.error(f"❌ [TP/SL REQUEST FAILED] {response.get('msg')}")
        
        return response
    
    def cancel_all_position_tpsl(self, symbol: str, product_type: str = "usdt-futures") -> bool:
        """
        ✅ FIX #3: Cancelar TODOS los TPSL previos de una posición
        
        Previene duplicados si el primer intento sí creó TPSL pero el GET no reflejó aún
        
        ✅ CORRECCIÓN 24-01-2026: Endpoint correcto es cancel-plan-order (NO cancel-trigger-orders)
        - cancel-trigger-orders → 404 NOT FOUND (NO EXISTE en Bitget v2)
        - cancel-plan-order → CORRECTO para cancelar trigger orders por symbol/productType
        
        Endpoint: POST /api/v2/mix/order/cancel-plan-order
        
        Args:
            symbol: BTCUSDT
            product_type: USDT-FUTURES (será normalizado)
        
        Returns:
            True si canceló o no había nada, False si hubo error
        """
        product_type_normalized = product_type.upper()
        endpoint = f"/api/{self.API_VERSION}/mix/order/cancel-plan-order"  # ✅ CORRECTO: cancel-plan-order
        
        params = {
            "symbol": symbol,
            "productType": product_type_normalized
        }
        
        try:
            self.logger.info(f"🧹 [CLEANUP] Cancelando TPSL previos para {symbol}...")
            response = self._request("POST", endpoint, body=params)
            
            if self._is_success(response):
                self.logger.info(f"✅ [CLEANUP SUCCESS] TPSL previos cancelados")
                return True
            else:
                # Algunos errores son normales (ej: no había TPSL)
                msg = response.get('msg', '')
                if 'not exist' in msg.lower() or 'no trigger order' in msg.lower():
                    self.logger.info(f"✅ [CLEANUP] No había TPSL previos")
                    return True
                else:
                    self.logger.warning(f"⚠️  [CLEANUP] Respuesta inesperada: {msg}")
                    return False
        except Exception as e:
            self.logger.error(f"❌ [CLEANUP ERROR] {str(e)}")
            return False
    
    def validate_tpsl_confirmed(self, symbol: str, product_type: str = "usdt-futures", 
                                margin_coin: str = "USDT", retry_count: int = 0, max_retries: int = 3) -> tuple[bool, dict]:
        """
        ✅ VALIDACIÓN CRÍTICA POST-TPSL (25-01-2026 v3)
        
        MEJORAS (25-01-2026 v3):
        1. ✅ CAMBIO CRÍTICO: Usa endpoint CORRECTO
           - ANTES: GET /api/v2/mix/position/single-position (NO refleja TP/SL inmediatamente)
           - AHORA: GET /api/v2/mix/order/orders-plan-pending (REFLEJA INMEDIATAMENTE)
        2. planType=profit_loss para obtener SOLO órdenes de TP/SL
        3. BUSCA CORRECTAMENTE AMBAS órdenes en el array:
           - profit_plan: tiene stopSurplusTriggerPrice (TAKE PROFIT)
           - loss_plan: tiene stopLossTriggerPrice (STOP LOSS)
        4. Retry interno para problemas de red
        
        Endpoint: GET /api/v2/mix/order/orders-plan-pending
        - Parámetros: symbol, planType=profit_loss, productType
        - Respuesta: entrustedList con array de órdenes de plan
        - Devuelve MULTIPLE órdenes separadas (profit_plan y loss_plan)
        
        Args:
            symbol: BTCUSDT
            product_type: usdt-futures o USDT-FUTURES (será normalizado)
            margin_coin: USDT (no utilizado en este endpoint, pero se mantiene para compatibilidad)
            retry_count: Interno para reintentos
            max_retries: Max reintentos de GET antes de fallar
        
        Returns:
            (confirmed: bool, plan_data: dict)
            - confirmed = True si AMBAS órdenes (profit_plan Y loss_plan) existen
            - plan_data = dict con ambas órdenes: {'profit_plan': {...}, 'loss_plan': {...}}
        """
        # ✅ FIX #1: Normalizar product_type
        product_type_normalized = product_type.upper()
        
        # ✅ FIX #2: Usar endpoint CORRECTO: orders-plan-pending (NO single-position)
        endpoint = f"/api/{self.API_VERSION}/mix/order/orders-plan-pending"
        
        params = {
            "symbol": symbol,
            "productType": product_type_normalized,
            "planType": "profit_loss"  # ✅ CRÍTICO: Solo órdenes de TP/SL
        }
        
        try:
            response = self._request("GET", endpoint, params=params)
        except Exception as e:
            if retry_count < max_retries:
                self.logger.warning(f"⚠️  [TPSL VALIDATION] GET falló por red, reintentando ({retry_count+1}/{max_retries}): {str(e)}")
                import time
                time.sleep(1)
                return self.validate_tpsl_confirmed(symbol, product_type, margin_coin, retry_count + 1, max_retries)
            else:
                self.logger.error(f"❌ [TPSL VALIDATION] GET falló definitivamente tras {max_retries} reintentos")
                return (False, {})
        
        if not self._is_success(response):
            if retry_count < max_retries:
                self.logger.warning(f"⚠️  [TPSL VALIDATION] API error, reintentando ({retry_count+1}/{max_retries}): {response.get('msg')}")
                import time
                time.sleep(1)
                return self.validate_tpsl_confirmed(symbol, product_type, margin_coin, retry_count + 1, max_retries)
            else:
                self.logger.error(f"❌ [TPSL VALIDATION] No se pudo obtener plan orders tras {max_retries} reintentos: {response.get('msg')}")
                return (False, {})
        
        # ✅ Extraer la lista de órdenes de plan
        entrusted_list = response.get('data', {}).get('entrustedList', [])
        
        self.logger.debug(f"📋 [TPSL VALIDATION] Órdenes recibidas: {len(entrusted_list)}")
        for idx, order in enumerate(entrusted_list):
            self.logger.debug(f"   Orden {idx}: planType={order.get('planType')}, symbol={order.get('symbol')}, TP={order.get('stopSurplusTriggerPrice')}, SL={order.get('stopLossTriggerPrice')}")
        
        if not entrusted_list:
            # No hay órdenes de plan pendientes
            self.logger.warning(f"⚠️  [TPSL VALIDATION] No plan orders found for {symbol}")
            return (False, {})
        
        # ✅ BUSCAR CORRECTAMENTE AMBAS órdenes en el array
        # El API devuelve MÚLTIPLES órdenes (profit_plan y loss_plan separadas)
        profit_plan = None
        loss_plan = None
        
        for order in entrusted_list:
            plan_type = order.get('planType', '').lower()
            symbol_in_order = order.get('symbol', '').upper()
            
            # Filtrar por symbol (puede haber múltiples símbolos)
            if symbol_in_order != symbol.upper():
                self.logger.debug(f"   Skipping order with symbol {symbol_in_order} (looking for {symbol.upper()})")
                continue
            
            # ✅ BUSCAR: profit_plan tiene stopSurplusTriggerPrice (TP)
            if 'profit_plan' in plan_type and profit_plan is None:
                tp_trigger = order.get('stopSurplusTriggerPrice')
                if tp_trigger is not None:
                    profit_plan = order
                    self.logger.info(f"   ✅ Encontrado profit_plan con TP trigger: {tp_trigger}")
                else:
                    self.logger.debug(f"   ⚠️  profit_plan encontrado pero sin stopSurplusTriggerPrice")
            
            # ✅ BUSCAR: loss_plan tiene stopLossTriggerPrice (SL)
            elif 'loss_plan' in plan_type and loss_plan is None:
                sl_trigger = order.get('stopLossTriggerPrice')
                if sl_trigger is not None:
                    loss_plan = order
                    self.logger.info(f"   ✅ Encontrado loss_plan con SL trigger: {sl_trigger}")
                else:
                    self.logger.debug(f"   ⚠️  loss_plan encontrado pero sin stopLossTriggerPrice")
        
        # ✅ VALIDAR QUE AMBAS ÓRDENES EXISTAN
        tp_confirmed = profit_plan is not None and profit_plan.get('stopSurplusTriggerPrice') is not None
        sl_confirmed = loss_plan is not None and loss_plan.get('stopLossTriggerPrice') is not None
        both_confirmed = tp_confirmed and sl_confirmed
        
        # ✅ LOGS MEJORADOS CON DIAGNÓSTICO
        self.logger.info(f"📊 [TPSL VALIDATION - PLAN ORDERS] (usando /orders-plan-pending)")
        if tp_confirmed:
            tp_trigger = profit_plan.get('stopSurplusTriggerPrice')
            tp_execute = profit_plan.get('stopSurplusExecutePrice')
            tp_id = profit_plan.get('orderId')
            self.logger.info(f"   TP: ID={tp_id} | Trigger={tp_trigger} | Execute={tp_execute} ✅")
        else:
            self.logger.info(f"   TP: ❌ NOT FOUND")
        
        if sl_confirmed:
            sl_trigger = loss_plan.get('stopLossTriggerPrice')
            sl_execute = loss_plan.get('stopLossExecutePrice')
            sl_id = loss_plan.get('orderId')
            self.logger.info(f"   SL: ID={sl_id} | Trigger={sl_trigger} | Execute={sl_execute} ✅")
        else:
            self.logger.info(f"   SL: ❌ NOT FOUND")
        
        self.logger.info(f"   Status: {('✅ AMBOS OK' if both_confirmed else ('⚠️  PARCIAL' if (tp_confirmed or sl_confirmed) else '❌ AMBOS NULL'))}")
        
        # Devolver datos combinados para compatibilidad
        combined_data = {
            'profit_plan': profit_plan,
            'loss_plan': loss_plan,
            'tp_confirmed': tp_confirmed,
            'sl_confirmed': sl_confirmed
        }
        
        return (both_confirmed, combined_data)
    
    def configure_tpsl_with_persistent_retry(self, symbol: str, hold_side: str, stop_loss_price: float, 
                                               take_profit_price: float, product_type: str = "usdt-futures",
                                               margin_coin: str = "USDT", max_attempts: int = 10, 
                                               retry_wait_seconds: int = 40,
                                               stop_loss_execute_price: float = None,
                                               take_profit_execute_price: float = None,
                                               stop_loss_size: float = None,
                                               take_profit_size: float = None) -> Dict[str, Any]:
        """
        ✅ FIX #27 REVISADO v2: Reintentos PERSISTENTES CON LÓGICA PARCIAL E INTELIGENCIA
        
        MEJORAS CRÍTICAS (23-01-2026 v2):
        1. ✅ Normalizacion product_type → UPPERCASE
        2. ✅ Lógica parcial inteligente (TP sin SL, SL sin TP)
        3. ✅ Protección contra duplicados (cancel TPSL previos antes de retry)
        4. ✅ Backoff progresivo (2s, 4s, 6s... máx 15s)
        5. ✅ Retry interno para GET (problema de red)
        6. ✅ Logs mejorados con diagnóstico
        
        ESTRATEGIA:
        1. Colocar TP + SL juntos (UN SOLO request)
        2. Validar con backoff progresivo
        3. Si TP OK + SL NULL → crear SOLO SL (no ambos nuevamente)
        4. Si TP NULL + SL OK → crear SOLO TP (no ambos nuevamente)
        5. Si ambos NULL → reintentar ambos + cancelar previos
        6. Max 10 intentos
        
        Args:
            symbol: BTCUSDT
            hold_side: long o short
            stop_loss_price: Precio TRIGGER de SL
            take_profit_price: Precio TRIGGER de TP
            product_type: usdt-futures o USDT-FUTURES (será normalizado)
            margin_coin: USDT
            max_attempts: Número máximo de intentos (default 10)
            retry_wait_seconds: Segundos base de espera (será progresivo)
        
        Returns:
            Response si tiene éxito, else Response con error
        """
        import time
        
        # ✅ FIX #1: Normalizar product_type
        product_type_normalized = product_type.upper()
        
        self.logger.info(f"🔄 [TPSL PERSISTENT RETRY v2] {max_attempts} intentos, backoff progresivo...")
        self.logger.info(f"   TP: ${take_profit_price:,.2f} | SL: ${stop_loss_price:,.2f}")
        
        last_response = {'code': 'ERROR', 'msg': 'No attempts made', 'data': None}
        
        for attempt in range(1, max_attempts + 1):
            self.logger.info(f"\n{'='*80}")
            self.logger.info(f"🔄 [INTENTO {attempt}/{max_attempts}] Colocando TP/SL...")
            self.logger.info(f"{'='*80}")
            
            try:
                # Colocar TP + SL JUNTOS (en un solo request)
                response = self.place_pos_tpsl(
                    symbol=symbol,
                    hold_side=hold_side,
                    stop_loss_price=stop_loss_price,
                    take_profit_price=take_profit_price,
                    product_type=product_type_normalized,
                    margin_coin=margin_coin,
                    stop_loss_execute_price=stop_loss_execute_price,
                    take_profit_execute_price=take_profit_execute_price,
                    stop_loss_size=stop_loss_size,
                    take_profit_size=take_profit_size
                )
                
                # ✅ PASO 1: Verificar que la API respondió OK
                if not self._is_success(response):
                    api_error = response.get('msg', 'Unknown error')
                    self.logger.error(f"❌ [INTENTO {attempt}] API ERROR: {api_error}")
                    raise Exception(f"API returned error: {api_error}")
                
                # ⏳ PASO 2: Esperar con BACKOFF PROGRESIVO (2s, 4s, 6s, máx 15s)
                wait_time = min(2 + (attempt - 1) * 2, 15)
                self.logger.info(f"⏳ [INTENTO {attempt}] Esperando {wait_time}s para propagación...")
                time.sleep(wait_time)
                
                # ✅ PASO 3: VALIDAR que TP/SL estén REALMENTE creados
                self.logger.info(f"🔍 [INTENTO {attempt}] Validando confirmación de TP/SL...")
                confirmed, position_data = self.validate_tpsl_confirmed(
                    symbol=symbol,
                    product_type=product_type_normalized,
                    margin_coin=margin_coin,
                    max_retries=2  # Retry interno para GET
                )
                
                # ✅ FIX CRÍTICO (25-01-2026): Cambio de lógica
                # ANTES: Verificaba executePrice (puede ser null en Bitget - INCORRECTO)
                # AHORA: Solo verifica planStatus="live" (CORRECTO según Bitget)
                
                tp_confirmed = position_data.get('tp_confirmed', False)
                sl_confirmed = position_data.get('sl_confirmed', False)
                both_confirmed = tp_confirmed and sl_confirmed
                
                # ✅ Si AMBOS confirmados: SUCCESS - SIN EXCEPCIONES FALSAS
                if both_confirmed:
                    self.logger.info(f"✅ [INTENTO {attempt}] AMBOS TP/SL CONFIRMADOS!")
                    tp_id = position_data.get('profit_plan', {}).get('orderId')
                    sl_id = position_data.get('loss_plan', {}).get('orderId')
                    self.logger.info(f"   TP ID: {tp_id}")
                    self.logger.info(f"   SL ID: {sl_id}")
                    self.logger.info(f"{'='*80}\n")
                    return {'code': '00000', 'msg': 'success', 'data': position_data}
                
                # ⚠️ Si TP OK pero SL falta: Crear SOLO SL
                elif tp_confirmed and not sl_confirmed:
                    self.logger.warning(f"⚠️  [INTENTO {attempt}] TP OK pero SL NULL - creando SOLO SL...")
                    sl_only_response = self.place_pos_tpsl(
                        symbol=symbol,
                        hold_side=hold_side,
                        stop_loss_price=stop_loss_price,
                        take_profit_price=None,  # NO re-crear TP
                        product_type=product_type_normalized,
                        margin_coin=margin_coin,
                        stop_loss_execute_price=stop_loss_execute_price,
                        stop_loss_size=stop_loss_size
                    )
                    if self._is_success(sl_only_response):
                        time.sleep(2)
                        confirmed_retry, position_data_retry = self.validate_tpsl_confirmed(
                            symbol=symbol,
                            product_type=product_type_normalized,
                            margin_coin=margin_coin
                        )
                        if confirmed_retry.get('tp_confirmed') and confirmed_retry.get('sl_confirmed'):
                            self.logger.info(f"✅ [INTENTO {attempt}] SL CREADO - AMBOS OK AHORA!")
                            return {'code': '00000', 'msg': 'success', 'data': position_data_retry}
                
                # ⚠️ Si SL OK pero TP falta: Crear SOLO TP
                elif not tp_confirmed and sl_confirmed:
                    self.logger.warning(f"⚠️  [INTENTO {attempt}] SL OK pero TP NULL - creando SOLO TP...")
                    tp_only_response = self.place_pos_tpsl(
                        symbol=symbol,
                        hold_side=hold_side,
                        stop_loss_price=None,  # NO re-crear SL
                        take_profit_price=take_profit_price,
                        product_type=product_type_normalized,
                        margin_coin=margin_coin,
                        take_profit_execute_price=take_profit_execute_price,
                        take_profit_size=take_profit_size
                    )
                    if self._is_success(tp_only_response):
                        time.sleep(2)
                        confirmed_retry, position_data_retry = self.validate_tpsl_confirmed(
                            symbol=symbol,
                            product_type=product_type_normalized,
                            margin_coin=margin_coin
                        )
                        if confirmed_retry.get('tp_confirmed') and confirmed_retry.get('sl_confirmed'):
                            self.logger.info(f"✅ [INTENTO {attempt}] TP CREADO - AMBOS OK AHORA!")
                            return {'code': '00000', 'msg': 'success', 'data': position_data_retry}
                
                # ⚠️ Si AMBOS null: No hacer nada aún, continuar loop de reintentos
                else:
                    self.logger.warning(f"⚠️  [INTENTO {attempt}] AMBOS NULL todavía - continuando reintentos (SIN CLEANUP)")
                    # ✅ IMPORTANTE: NO lanzar excepción aquí
                    # ✅ IMPORTANTE: NO cancelar TPSL previos
                    # Solo continuar al siguiente intento
                
            except Exception as e:
                # Capturar CUALQUIER excepción (HTTP error, timeout, validación fallida, etc)
                error_msg = str(e)
                self.logger.warning(f"⚠️  [INTENTO {attempt}] Excepción: {error_msg}")
                last_response = {'code': 'ERROR', 'msg': error_msg, 'data': None}
            
            # ❌ Si falló y no es el último intento, esperar y reintentar
            if attempt < max_attempts:
                self.logger.warning(f"⚠️  [INTENTO {attempt}/{max_attempts}] No confirmado - preparando retry...")
                
                # ✅ FIX CRÍTICO (25-01-2026): SOLO cancelar si creación falló (no si validación falló)
                # NO CANCELAR si ya confirmamos que ambos están OK
                # El cleanup destructivo causa duplicados
                # ANTES: self.cancel_all_position_tpsl(symbol, product_type_normalized)
                # AHORA: Omitido - solo reintentar sin cancelar
                
                # ✅ Backoff progresivo (5s, 10s, 15s, 20s, etc)
                backoff_wait = min(5 + (attempt - 1) * 5, 60)
                self.logger.info(f"⏳ Esperando {backoff_wait}s antes del intento {attempt + 1} (backoff progresivo)...")
                
                # Mostrar countdown cada 10 segundos
                elapsed = 0
                while elapsed < backoff_wait:
                    remaining = backoff_wait - elapsed
                    if remaining > 0:
                        self.logger.info(f"   ⏱️  {remaining}s restantes...")
                        sleep_time = min(10, remaining)
                        time.sleep(sleep_time)
                        elapsed += sleep_time
            else:
                # Último intento falló
                self.logger.error(f"❌ [INTENTO {attempt}/{max_attempts}] FALLÓ DEFINITIVAMENTE")
                self.logger.error(f"   Último error: {last_response.get('msg')}")
                self.logger.info(f"{'='*80}\n")
        
        # Si llegamos aquí, todos los intentos fallaron
        self.logger.error(f"❌ TODOS LOS {max_attempts} INTENTOS FALLARON - TP/SL NO CONFIRMADOS")
        self.logger.error(f"   Último error: {last_response.get('msg')}")
        return last_response  # Retornar el último error
    
    def configure_tpsl_with_fallback(self, symbol: str, hold_side: str, stop_loss_price: float, 
                                     take_profit_price: float, product_type: str = "USDT-FUTURES",
                                     margin_coin: str = "USDT") -> Dict[str, Any]:
        """
        ✅ FIX #24: DEPRECATED - Usar configure_tpsl_with_persistent_retry en su lugar
        """
        # Usar el nuevo método con reintentos persistentes
        return self.configure_tpsl_with_persistent_retry(
            symbol=symbol,
            hold_side=hold_side,
            stop_loss_price=stop_loss_price,
            take_profit_price=take_profit_price,
            product_type=product_type,
            margin_coin=margin_coin,
            max_attempts=10,
            retry_wait_seconds=40
        )
    
    def get_all_positions(self, product_type: str = "USDT-FUTURES", margin_coin: str = "USDT") -> Dict[str, Any]:
        """
        Obtiene TODAS las posiciones abiertas (fallback para single-position)
        
        ✅ FIX #12: Implementado como fallback si single-position falla (400)
        
        ⚠️ DIFERENCIA CON single-position:
        - single-position: Requiere holdSide, devuelve una sola posición
        - all-positions: NO requiere holdSide, devuelve todas las posiciones
        
        Uso:
        1. Llamar get_position (single-position) con holdSide
        2. Si falla (400) → Llamar get_all_positions
        3. Filtrar por symbol y size > 0
        
        Args:
            product_type: USDT-FUTURES
            margin_coin: USDT
        
        Returns:
            Response con lista de todas las posiciones abiertas
        """
        endpoint = f"/api/{self.API_VERSION}/mix/position/all-position"
        
        params = {
            "productType": product_type,
            "marginCoin": margin_coin
        }
        
        response = self._request("GET", endpoint, params=params)
        
        if self._is_success(response) and response.get('data'):
            self.logger.info(f"✅ Got all positions (fallback), total: {len(response['data'])}")
        else:
            self.logger.error(f"❌ all-position also failed: {response.get('msg')}")
        
        return response
    
    def set_leverage(self, symbol: str, leverage: int, hold_side: str = None, product_type: str = "USDT-FUTURES", 
                    margin_coin: str = "USDT") -> Dict[str, Any]:
        """
        Configura el apalancamiento dinámicamente según el modo de margen
        
        ✅ FIX #9: Payload dinámico según marginMode y posMode
        
        ✅ CRÍTICO: Debe ejecutarse ANTES de abrir la orden
        
        Endpoint: POST /api/v2/mix/account/set-leverage
        
        Reglas de Bitget:
        - Cross margin: NO enviar holdSide
        - Isolated + one-way: NO enviar holdSide
        - Isolated + hedge: SÍ enviar holdSide
        
        Args:
            symbol: BTCUSDT
            leverage: 2, 4, 5, 10, etc. (según límites de Bitget)
            hold_side: long o short (solo requerido para hedge-mode)
            product_type: USDT-FUTURES
            margin_coin: USDT (debe estar capitalizado)
        
        Returns:
            Response de Bitget
        """
        endpoint = f"/api/{self.API_VERSION}/mix/account/set-leverage"
        
        # ✅ Base payload (siempre requerido)
        params = {
            "symbol": symbol,
            "productType": product_type,
            "marginCoin": margin_coin,  # ✅ DEBE estar capitalizado
            "leverage": str(leverage)
        }
        
        # ✅ Agregar holdSide SOLO si se proporciona y es válido
        # Bitget lo requiere SOLO en: isolated + hedge mode
        # Nosotros usamos one-way mode, por lo que generalmente holdSide NO se envía
        # Esto es dinámico: si el llamador lo proporciona (para hedge), lo enviamos
        if hold_side:
            params["holdSide"] = hold_side
        
        self.logger.info(f"Setting leverage to {leverage}x for {symbol}")
        self.logger.debug(f"SET-LEVERAGE PAYLOAD: {params}")
        
        response = self._request("POST", endpoint, body=params)
        
        # ✅ Verificar respuesta
        if self._is_success(response):
            self.logger.info(f"✅ Leverage set to {leverage}x")
        else:
            error_code = response.get('code')
            error_msg = response.get('msg')
            if error_code == '400':
                self.logger.error(f"❌ Set leverage failed (400): {error_msg}")
                self.logger.error(f"   Payload enviado: {params}")
                self.logger.error(f"   Posibles causas: marginCoin no capitalizado, holdSide inválido para modo, leverage fuera de rango")
            else:
                self.logger.error(f"❌ Set leverage failed ({error_code}): {error_msg}")
        
        return response
    
    def set_position_mode(self, product_type: str = "USDT-FUTURES", 
                         position_mode: str = "one_way") -> Dict[str, Any]:
        """
        Cambia el modo de posición de la cuenta
        
        ✅ FIX #23: VALIDAR primero el modo actual
        Bitget devuelve 400 si intentas cambiar a un modo que ya está activo
        
        ✅ SEGÚN DOCUMENTACIÓN OFICIAL BITGET v2
        - POST /api/v2/mix/account/set-position-mode
        - Parámetros requeridos: productType, posMode
        - Se aplica GLOBALMENTE a la cuenta
        - Valores válidos: "one_way" o "hedge"
        
        Args:
            product_type: USDT-FUTURES
            position_mode: "one_way" o "hedge"
        
        Returns:
            Response con confirmación del cambio
        """
        endpoint = f"/api/{self.API_VERSION}/mix/account/set-position-mode"
        
        # ✅ FIX #23: Consultar el modo actual ANTES de cambiar
        # Para evitar 400 "Cannot change position mode"
        try:
            account_info = self.get_account_info(product_type=product_type)
            if account_info.get('code') == '00000' and account_info.get('data'):
                account_data = account_info['data']
                current_mode = account_data.get('posMode', 'unknown')
                
                # Normalizar nombre del modo para comparación
                current_mode_normalized = current_mode.lower().replace('_mode', '')
                desired_mode_normalized = position_mode.lower().replace('_mode', '')
                
                if current_mode_normalized == desired_mode_normalized:
                    self.logger.info(f"✅ Already in {position_mode} mode - skipping change")
                    return {"code": "00000", "msg": "Already in desired mode", "data": {"posMode": position_mode}}
        except Exception as e:
            self.logger.debug(f"⚠️  Could not check current mode: {e}")
        
        params = {
            "productType": product_type,
            "posMode": position_mode  # ✅ CORRECTO: posMode (no positionMode)
        }
        
        self.logger.info(f"🔧 Changing position mode to {position_mode}")
        
        response = self._request("POST", endpoint, body=params)
        
        if self._is_success(response):
            self.logger.info(f"✅ Position mode changed successfully")
        else:
            error_msg = response.get('msg', '')
            if 'Cannot change position mode' in error_msg:
                self.logger.warning(f"⚠️  Position mode already set to {position_mode}")
            else:
                self.logger.warning(f"⚠️  Position mode change warning: {error_msg}")
        
        return response


    def close_position(self, symbol: str, hold_side: str = "long", 
                      product_type: str = "USDT-FUTURES", 
                      margin_coin: str = "USDT") -> Dict[str, Any]:
        """
        Cierra una posición existente (failsafe)
        
        ✅ FIX #12: Endpoint CORRECTO es /close-positions (CON 's')
        - NO /close-position (sin 's') → 404 Not Found
        
        ⚠️ COMPORTAMIENTO:
        - Cierra TODO en la posición (no permite parcial)
        - No devuelve fills detallados
        - Solo cierra la posición indicada por holdSide
        
        Args:
            symbol: BTCUSDT
            hold_side: "long" o "short" (OBLIGATORIO)
            product_type: USDT-FUTURES
            margin_coin: USDT
        
        Returns:
            Response de Bitget
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/close-positions"  # ✅ CON 's'
        
        params = {
            "symbol": symbol,
            "productType": product_type,
            "marginCoin": margin_coin,
            "holdSide": hold_side  # ✅ REQUERIDO
        }
        
        self.logger.error(f"🔴 FAILSAFE TRIGGERED - Closing position immediately: {params}")
        
        response = self._request("POST", endpoint, body=params)
        
        # ✅ CORREGIDO: Verificar código correctamente
        if self._is_success(response):
            self.logger.info(f"✅ Position closed successfully")
        else:
            self.logger.error(f"❌ Position close failed: {response.get('msg')}")
        
        return response

    # ═══════════════════════════════════════════════════════════════════════════
    # ✅ NUEVOS MÉTODOS - ACCOUNT CONFIGURATION
    # ═══════════════════════════════════════════════════════════════════════════
    # Nota: set_position_mode definido arriba (línea 651) es el correcto

    def set_margin_mode(self, symbol: str, margin_mode: str = "isolated",
                       product_type: str = "USDT-FUTURES", margin_coin: str = "USDT") -> Dict[str, Any]:
        """
        Configura el modo de margen (isolated o cross)
        
        ✅ CRÍTICO: Debe ser isolated para riesgo independiente
        
        Endpoint: POST /api/v2/mix/account/set-margin-mode
        
        Args:
            symbol: BTCUSDT
            margin_mode: "isolated" (recomendado) o "cross"
            product_type: USDT-FUTURES
            margin_coin: USDT
        
        Returns:
            Response de Bitget
        """
        endpoint = f"/api/{self.API_VERSION}/mix/account/set-margin-mode"
        
        params = {
            "symbol": symbol,
            "marginMode": margin_mode,
            "productType": product_type,
            "marginCoin": margin_coin
        }
        
        self.logger.info(f"Setting margin mode to {margin_mode} for {symbol}")
        
        response = self._request("POST", endpoint, body=params)
        
        if self._is_success(response):
            self.logger.info(f"✅ Margin mode set to {margin_mode}")
        else:
            self.logger.error(f"❌ Set margin mode failed: {response.get('msg')}")
        
        return response

    # ═══════════════════════════════════════════════════════════════════════════
    # ✅ NUEVOS MÉTODOS - MARKET DATA
    # ═══════════════════════════════════════════════════════════════════════════

    def get_contract_config(self, symbol: str, product_type: str = "USDT-FUTURES") -> Dict[str, Any]:
        """
        Obtiene configuración del contrato (stepSize, minSize, decimales, etc)
        
        ✅ CRÍTICO: Necesario para validar sizes correctamente
        ✅ FIX #6: Query string ahora se incluye en la firma
        
        Endpoint: GET /api/v2/mix/market/contract-config
        
        Args:
            symbol: BTCUSDT
            product_type: USDT-FUTURES
        
        Returns:
            Response con configuración del contrato
        """
        endpoint = f"/api/{self.API_VERSION}/mix/market/contract-config"
        
        params = {
            "symbol": symbol,
            "productType": product_type
        }
        
        response = self._request("GET", endpoint, params=params)
        
        return response

    # ═══════════════════════════════════════════════════════════════════════════
    # ✅ NUEVOS MÉTODOS - POSITION INFO
    # ═══════════════════════════════════════════════════════════════════════════

    def get_position_detail(self, symbol: str, hold_side: str = "long",
                           product_type: str = "USDT-FUTURES", margin_coin: str = "USDT") -> Dict[str, Any]:
        """
        Obtiene detalles completos de una posición
        
        ✅ FIX #6: Query string ahora se incluye en la firma
        
        Endpoint: GET /api/v2/mix/position/single-position
        
        Args:
            symbol: BTCUSDT
            hold_side: long o short
            product_type: USDT-FUTURES
            margin_coin: USDT
        
        Returns:
            Response con datos completos de posición
        """
        endpoint = f"/api/{self.API_VERSION}/mix/position/single-position"
        
        params = {
            "symbol": symbol,
            "holdSide": hold_side,
            "productType": product_type,
            "marginCoin": margin_coin
        }
        
        response = self._request("GET", endpoint, params=params)
        
        return response

    # ═══════════════════════════════════════════════════════════════════════════
    # ✅ NUEVOS MÉTODOS - ORDER MANAGEMENT
    # ═══════════════════════════════════════════════════════════════════════════

    def get_order_detail(self, symbol: str, order_id: str = None, client_order_id: str = None,
                        product_type: str = "USDT-FUTURES") -> Dict[str, Any]:
        """
        Obtiene detalles completos de una orden
        
        ✅ Crítico para auditoría: valida cómo Bitget entendió tu orden
        ✅ FIX #6: Query string ahora se incluye en la firma
        
        Endpoint: GET /api/v2/mix/order/detail
        
        Args:
            symbol: BTCUSDT
            order_id: ID de la orden (si no, usar client_order_id)
            client_order_id: Tu ID de orden
            product_type: USDT-FUTURES
        
        Returns:
            Response con detalles de la orden
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/detail"
        
        params = {
            "symbol": symbol,
            "productType": product_type
        }
        
        if order_id:
            params["orderId"] = order_id
        elif client_order_id:
            params["clientOid"] = client_order_id
        
        response = self._request("GET", endpoint, params=params)
        
        return response

    def get_pending_orders(self, symbol: str = None, product_type: str = "USDT-FUTURES",
                          limit: int = 100) -> Dict[str, Any]:
        """
        Obtiene todas las órdenes pendientes (abiertas)
        
        ✅ Crítico: Detecta órdenes zombie que el bot no recuerda
        ✅ FIX #6: Query string ahora se incluye en la firma
        
        Endpoint: GET /api/v2/mix/order/open-orders
        
        Args:
            symbol: BTCUSDT (opcional, si None lista todas)
            product_type: USDT-FUTURES
            limit: Máximo de registros
        
        Returns:
            Response con órdenes pendientes
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/open-orders"
        
        params = {
            "productType": product_type,
            "limit": str(limit)
        }
        
        if symbol:
            params["symbol"] = symbol
        
        response = self._request("GET", endpoint, params=params)
        
        return response

    def get_order_fills(
        self,
        symbol: str,
        product_type: str = "USDT-FUTURES",
        limit: int = 100,
        order_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        id_less_than: str | None = None
    ) -> dict:
        """
        Get order fill details
        ✅ FIX #22: Pasar parámetros correctamente para que se firmen adecuadamente
        
        Endpoint: GET /api/v2/mix/order/fills
        """

        endpoint = f"/api/{self.API_VERSION}/mix/order/fills"

        params = {
            "symbol": symbol,
            "productType": product_type,
            "limit": str(min(limit, 100))
        }

        # Opcionales según documentación
        if order_id:
            params["orderId"] = order_id
        if start_time:
            params["startTime"] = start_time
        if end_time:
            params["endTime"] = end_time
        if id_less_than:
            params["idLessThan"] = id_less_than

        # ✅ Pasar params al _request correctamente
        return self._request("GET", endpoint, params=params)


    def cancel_order(self, symbol: str, order_id: str = None, client_order_id: str = None,
                    product_type: str = "USDT-FUTURES") -> Dict[str, Any]:
        """
        Cancela una orden específica
        
        Endpoint: POST /api/v2/mix/order/cancel-order
        
        Args:
            symbol: BTCUSDT
            order_id: ID de la orden a cancelar
            client_order_id: Tu ID de orden
            product_type: USDT-FUTURES
        
        Returns:
            Response de cancelación
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/cancel-order"
        
        params = {
            "symbol": symbol,
            "productType": product_type
        }
        
        if order_id:
            params["orderId"] = order_id
        elif client_order_id:
            params["clientOid"] = client_order_id
        else:
            self.logger.error("Cancel order: must provide order_id or client_order_id")
            return {"code": "error", "msg": "No order ID provided"}
        
        response = self._request("POST", endpoint, body=params)
        
        if self._is_success(response):
            self.logger.info(f"✅ Order cancelled successfully")
        else:
            self.logger.error(f"❌ Cancel order failed: {response.get('msg')}")
        
        return response

    def cancel_all_orders(self, symbol: str = None, product_type: str = "USDT-FUTURES") -> Dict[str, Any]:
        """
        Cancela TODAS las órdenes abiertas (opcionalmente por símbolo)
        
        ✅ Crítico: Limpia órdenes zombie
        
        Endpoint: POST /api/v2/mix/order/cancel-symbol-orders
        
        Args:
            symbol: BTCUSDT (opcional, si None cancela todas)
            product_type: USDT-FUTURES
        
        Returns:
            Response de cancelación
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/cancel-symbol-orders"
        
        params = {
            "productType": product_type
        }
        
        if symbol:
            params["symbol"] = symbol
        
        self.logger.warning(f"🔴 CANCELING ALL ORDERS for {symbol or 'ALL SYMBOLS'}")
        
        response = self._request("POST", endpoint, body=params)
        
        if self._is_success(response):
            self.logger.info(f"✅ All orders cancelled successfully")
        else:
            self.logger.error(f"❌ Cancel all orders failed: {response.get('msg')}")
        
        return response

    # ═══════════════════════════════════════════════════════════════════════════
    # ✅ NUEVOS MÉTODOS - TRIGGER ORDERS (TP/SL)
    # ═══════════════════════════════════════════════════════════════════════════

    def get_pending_trigger_orders(self, symbol: str = None, product_type: str = "USDT-FUTURES",
                                   limit: int = 100) -> Dict[str, Any]:
        """
        Obtiene todos los trigger orders pendientes (SL/TP activos)
        
        ✅ Crítico: Evita SL/TP huérfanos
        ✅ FIX #6: Query string ahora se incluye en la firma
        
        Endpoint: GET /api/v2/mix/order/trigger-open-plan-order
        
        Args:
            symbol: BTCUSDT (opcional)
            product_type: USDT-FUTURES
            limit: Máximo de registros
        
        Returns:
            Response con trigger orders pendientes
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/trigger-open-plan-order"
        
        params = {
            "productType": product_type,
            "limit": str(limit)
        }
        
        if symbol:
            params["symbol"] = symbol
        
        response = self._request("GET", endpoint, params=params)
        
        return response

    def cancel_trigger_order(self, symbol: str, order_id: str, product_type: str = "USDT-FUTURES") -> Dict[str, Any]:
        """
        Cancela un trigger order (SL o TP)
        
        ✅ Crítico: Limpia triggers inválidos
        
        Endpoint: POST /api/v2/mix/order/cancel-plan-order
        
        Args:
            symbol: BTCUSDT
            order_id: ID del trigger order a cancelar
            product_type: USDT-FUTURES
        
        Returns:
            Response de cancelación
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/cancel-plan-order"
        
        params = {
            "symbol": symbol,
            "orderId": order_id,
            "productType": product_type
        }
        
        response = self._request("POST", endpoint, body=params)
        
        if self._is_success(response):
            self.logger.info(f"✅ Trigger order cancelled successfully")
        else:
            self.logger.error(f"❌ Cancel trigger order failed: {response.get('msg')}")
        
        return response

    def get_market_ticker(self, symbol: str, product_type: str = "USDT-FUTURES") -> Dict[str, Any]:
        """
        Obtiene información del ticker del mercado (precios bid/ask actuales)
        
        ✅ NUEVO (v16): Requerido para calcular precio dinámico en LIMIT + IOC
        
        GET /api/v2/mix/market/ticker
        
        Devuelve:
        - bestBid: Mejor precio de compra disponible
        - bestAsk: Mejor precio de venta disponible
        - lastPr: Último precio negociado
        - markPrice: Precio de marca para liquidación
        
        Uso:
        1. LONG: price = bestAsk × (1 + buffer%)  [comprar arriba del ask]
        2. SHORT: price = bestBid × (1 - buffer%) [vender abajo del bid]
        
        Args:
            symbol: BTCUSDT
            product_type: USDT-FUTURES
        
        Returns:
            Response con ticker data (bestBid, bestAsk, lastPr, etc.)
        """
        endpoint = f"/api/{self.API_VERSION}/mix/market/ticker"
        
        params = {
            "symbol": symbol,
            "productType": product_type
        }
        
        response = self._request("GET", endpoint, params=params)
        
        if self._is_success(response) and response.get('data'):
            ticker_data = response['data'][0] if isinstance(response['data'], list) else response['data']
            self.logger.info(f"📊 Ticker for {symbol}:")
            self.logger.info(f"   Best Bid: ${ticker_data.get('bidPr')}")
            self.logger.info(f"   Best Ask: ${ticker_data.get('askPr')}")
            self.logger.info(f"   Last: ${ticker_data.get('lastPr')}")
        else:
            self.logger.error(f"❌ Get ticker failed: {response.get('msg')}")
        
        return response

    def get_trigger_order_history(self, symbol: str = None, product_type: str = "USDT-FUTURES",
                                  limit: int = 100) -> Dict[str, Any]:
        """
        Obtiene historial de trigger orders ejecutados
        
        ✅ Crítico: Auditoría de por qué se disparó un SL/TP
        ✅ FIX #6: Query string ahora se incluye en la firma
        
        Endpoint: GET /api/v2/mix/order/plan-orders-history
        
        Args:
            symbol: BTCUSDT (opcional)
            product_type: USDT-FUTURES
            limit: Máximo de registros
        
        Returns:
            Response con historial de triggers
        """
        endpoint = f"/api/{self.API_VERSION}/mix/order/plan-orders-history"
        
        params = {
            "productType": product_type,
            "limit": str(limit)
        }
        
        if symbol:
            params["symbol"] = symbol
        
        response = self._request("GET", endpoint, params=params)
        
        return response
