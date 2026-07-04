import os
import json
import requests
from dotenv import load_dotenv

# 스크립트 실행 경로와 관계없이 파일이 위치한 폴더의 .env 로드 보장
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

class KiwoomClient:
    """키움 REST API 연동 및 Mock 데이터 제공 클라이언트 (계좌별 AppKey/SecretKey 매핑 지원)"""
    def __init__(self, use_mock=True):
        env_mock = os.getenv("KIWOOM_USE_MOCK", "true").lower() == "true"
        self.use_mock = use_mock if use_mock is not None else env_mock
        self.base_url = "https://mockapi.kiwoom.com" if self.use_mock else "https://api.kiwoom.com"
        self.access_tokens = {} # account_no -> access_token

    def get_access_token(self, account_no, app_key=None, secret_key=None):
        """계좌별 접근토큰 발급 (au10001)"""
        if account_no in self.access_tokens:
            return self.access_tokens[account_no]

        # 계좌별 맞춤 AppKey, SecretKey 확보 (인자값 우선, 없으면 환경변수 동적 탐색)
        target_app_key = app_key or os.getenv(f"KIWOOM_APP_KEY_{account_no}") or os.getenv("KIWOOM_APP_KEY")
        target_secret_key = secret_key or os.getenv(f"KIWOOM_SECRET_KEY_{account_no}") or os.getenv("KIWOOM_SECRET_KEY")

        if self.use_mock or not target_app_key or not target_secret_key:
            token = f"mock_access_token_{account_no}_12345"
            self.access_tokens[account_no] = token
            return token

        url = f"{self.base_url}/oauth2/token"
        headers = {"Content-Type": "application/json;charset=UTF-8"}
        body = {
            "grant_type": "client_credentials",
            "appkey": target_app_key,
            "secretkey": target_secret_key
        }
        try:
            res = requests.post(url, headers=headers, json=body, timeout=10)
            if res.status_code == 200:
                data = res.json()
                token = data.get("token")
                self.access_tokens[account_no] = token
                return token
            else:
                print(f"[KiwoomAPI Error] Token request failed for account {account_no}: {res.status_code} {res.text}")
                token = f"mock_access_token_fallback_{account_no}"
                self.access_tokens[account_no] = token
                return token
        except Exception as e:
            print(f"[KiwoomAPI Exception] {e}")
            token = f"mock_access_token_fallback_{account_no}"
            self.access_tokens[account_no] = token
            return token

    def get_account_balance(self, account_no, sector_name=None):
        """계좌 잔고 및 보유 종목 조회 (kt00018 연동 또는 Mock 데이터)"""
        token = self.get_access_token(account_no)
        if self.use_mock or not token or token.startswith("mock_"):
            return self._get_mock_account_balance(account_no, sector_name)

        url = f"{self.base_url}/api/dostk/acnt"
        headers = {
            "Content-Type": "application/json;charset=UTF-8",
            "authorization": f"Bearer {token}",
            "api-id": "kt00018"
        }
        body = {
            "qry_tp": "1",
            "dmst_stex_tp": "KRX"
        }
        try:
            res = requests.post(url, headers=headers, json=body, timeout=10)
            if res.status_code == 200:
                data = res.json()
                if data.get("return_code", 0) != 0:
                    print(f"[KiwoomAPI Error] kt00018 failed for account {account_no}: {data.get('return_msg')}")
                    return self._get_mock_account_balance(account_no, sector_name)
                
                # 파싱 처리
                total_asset = int(data.get("prsm_dpst_aset_amt", 0))  # 추정예탁자산금액
                raw_holdings = data.get("acnt_evlt_remn_indv_tot") or []
                
                holdings = []
                for item in raw_holdings:
                    raw_code = item.get("stk_cd", "")
                    stock_code = raw_code.lstrip("A") if raw_code else ""
                    
                    holdings.append({
                        "stock_code": stock_code,
                        "stock_name": item.get("stk_nm", ""),
                        "quantity": int(item.get("rmnd_qty", 0)),
                        "avg_price": int(item.get("pur_pric", 0)),
                        "current_price": int(item.get("cur_prc", 0)),
                        "eval_amount": int(item.get("evlt_amt", 0)),
                        "weight": float(item.get("poss_rt", 0.0))
                    })
                
                return {
                    "account_no": account_no,
                    "total_asset": total_asset,
                    "holdings": holdings
                }
            else:
                print(f"[KiwoomAPI HttpError] kt00018 failed for account {account_no} with status {res.status_code}")
                return self._get_mock_account_balance(account_no, sector_name)
        except Exception as e:
            print(f"[KiwoomAPI Exception] kt00018 failed for account {account_no}: {e}")
            return self._get_mock_account_balance(account_no, sector_name)

    def _get_mock_account_balance(self, account_no, sector_name):
        """계좌별 모의 보유종목 및 잔고 데이터 구축"""
        mock_portfolios = {
            "61724222": {
                "account_no": "61724222",
                "total_asset": 52000000,
                "holdings": [
                    {"stock_code": "003230", "stock_name": "삼양식품", "quantity": 50, "avg_price": 580000, "current_price": 640000, "eval_amount": 32000000, "weight": 61.5},
                    {"stock_code": "352820", "stock_name": "하이브", "quantity": 40, "avg_price": 190000, "current_price": 210000, "eval_amount": 8400000, "weight": 16.2},
                    {"stock_code": "090430", "stock_name": "아모레퍼시픽", "quantity": 45, "avg_price": 120000, "current_price": 135000, "eval_amount": 6075000, "weight": 11.7},
                    {"stock_code": "005930", "stock_name": "삼성전자", "quantity": 70, "avg_price": 75000, "current_price": 79000, "eval_amount": 5530000, "weight": 10.6}
                ]
            },
            "66414180": {
                "account_no": "66414180",
                "total_asset": 78000000,
                "holdings": [
                    {"stock_code": "005380", "stock_name": "현대차", "quantity": 120, "avg_price": 230000, "current_price": 270000, "eval_amount": 32400000, "weight": 41.5},
                    {"stock_code": "042660", "stock_name": "한화오션", "quantity": 600, "avg_price": 28000, "current_price": 35000, "eval_amount": 21000000, "weight": 26.9},
                    {"stock_code": "329180", "stock_name": "HD현대중공업", "quantity": 110, "avg_price": 140000, "current_price": 180000, "eval_amount": 19800000, "weight": 25.4},
                    {"stock_code": "035720", "stock_name": "카카오", "quantity": 110, "avg_price": 50000, "current_price": 43600, "eval_amount": 4796000, "weight": 6.2}
                ]
            },
            "61980314": {
                "account_no": "61980314",
                "total_asset": 65000000,
                "holdings": [
                    {"stock_code": "105560", "stock_name": "KB금융", "quantity": 350, "avg_price": 68000, "current_price": 85000, "eval_amount": 29750000, "weight": 45.8},
                    {"stock_code": "055550", "stock_name": "신한지주", "quantity": 300, "avg_price": 42000, "current_price": 52000, "eval_amount": 15600000, "weight": 24.0},
                    {"stock_code": "017670", "stock_name": "SK텔레콤", "quantity": 250, "avg_price": 50000, "current_price": 56000, "eval_amount": 14000000, "weight": 21.5},
                    {"stock_code": "034020", "stock_name": "두산에너빌리티", "quantity": 270, "avg_price": 18000, "current_price": 21000, "eval_amount": 5670000, "weight": 8.7}
                ]
            },
            "31141599": {
                "account_no": "31141599",
                "total_asset": 45000000,
                "holdings": [
                    {"stock_code": "196170", "stock_name": "알테오젠", "quantity": 70, "avg_price": 220000, "current_price": 310000, "eval_amount": 21700000, "weight": 48.2},
                    {"stock_code": "009420", "stock_name": "한올바이오파마", "quantity": 300, "avg_price": 33000, "current_price": 41000, "eval_amount": 12300000, "weight": 27.3},
                    {"stock_code": "041510", "stock_name": "에스엠", "quantity": 80, "avg_price": 80000, "current_price": 92000, "eval_amount": 7360000, "weight": 16.4},
                    {"stock_code": "024110", "stock_name": "기업은행", "quantity": 260, "avg_price": 12000, "current_price": 14000, "eval_amount": 3640000, "weight": 8.1}
                ]
            },
            "66335936": {
                "account_no": "66335936",
                "total_asset": 95000000,
                "holdings": [
                    {"stock_code": "000660", "stock_name": "SK하이닉스", "quantity": 200, "avg_price": 170000, "current_price": 225000, "eval_amount": 45000000, "weight": 47.4},
                    {"stock_code": "042700", "stock_name": "한미반도체", "quantity": 180, "avg_price": 110000, "current_price": 145000, "eval_amount": 26100000, "weight": 27.5},
                    {"stock_code": "267260", "stock_name": "HD현대일렉트릭", "quantity": 40, "avg_price": 240000, "current_price": 330000, "eval_amount": 13200000, "weight": 13.9},
                    {"stock_code": "041190", "stock_name": "우리기술투자", "quantity": 1350, "avg_price": 8000, "current_price": 7920, "eval_amount": 10692000, "weight": 11.2}
                ]
            }
        }
        return mock_portfolios.get(account_no, {
            "account_no": account_no,
            "total_asset": 10000000,
            "holdings": []
        })
