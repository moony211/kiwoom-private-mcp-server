import os
import json
import sys
from mcp.server.fastmcp import FastMCP
from kiwoom_client import KiwoomClient

# Windows 콘솔 UTF-8 출력 재설정
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# FastMCP 서버 생성
mcp = FastMCP("Kiwoom REST API Private MCP Server")

# 계좌 설정 파일 경로
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_CONFIG_PATH = os.path.join(BASE_DIR, "accounts_config.json")

@mcp.tool()
def get_accounts() -> str:
    """설정된 키움증권 계좌 목록과 각 계좌별로 지정된 타겟 섹터 및 상세 설명을 조회합니다.
    
    Returns:
        JSON 형식의 계좌 목록 데이터
    """
    try:
        if not os.path.exists(ACCOUNTS_CONFIG_PATH):
            return json.dumps({"error": f"설정 파일을 찾을 수 없습니다: {ACCOUNTS_CONFIG_PATH}. accounts_config.json.example 파일을 참고하여 accounts_config.json을 생성하십시오."}, ensure_ascii=False)
            
        with open(ACCOUNTS_CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
            
        return json.dumps(config, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": f"계좌 목록 조회 중 예외 발생: {str(e)}"}, ensure_ascii=False)

@mcp.tool()
def get_account_balance(account_no: str, use_mock: bool = None) -> str:
    """특정 계좌의 총 평가 자산 및 상세 보유 종목 리스트(평가금액, 비중, 평단가 등)를 조회합니다.
    
    Args:
        account_no: 조회할 키움증권 계좌 번호 (예: '61724222')
        use_mock: Mock 데이터를 강제로 사용할지 여부 (기본값: None, .env의 KIWOOM_USE_MOCK 설정을 따름)
                  
    Returns:
        JSON 형식의 계좌 잔고 및 보유 종목 데이터
    """
    try:
        # 계좌 유효성 검증 및 지정 섹터 획득
        sector_name = None
        if os.path.exists(ACCOUNTS_CONFIG_PATH):
            with open(ACCOUNTS_CONFIG_PATH, "r", encoding="utf-8") as f:
                config = json.load(f)
            accounts = config.get("accounts", [])
            matched_acc = next((a for a in accounts if a["account_no"] == account_no), None)
            if not matched_acc:
                return json.dumps({"error": f"설정에서 계좌 번호 '{account_no}'를 찾을 수 없습니다."}, ensure_ascii=False)
            sector_name = matched_acc.get("sector_name")
            
        # KiwoomClient를 사용하여 계좌 잔고 가져오기
        client = KiwoomClient(use_mock=use_mock)
        balance = client.get_account_balance(account_no, sector_name)
        
        return json.dumps(balance, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": f"계좌 잔고 조회 중 예외 발생: {str(e)}"}, ensure_ascii=False)

def main():
    mcp.run()

if __name__ == "__main__":
    main()
