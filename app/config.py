from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    model_config=SettingsConfigDict(env_file='.env',extra='ignore')
    app_name:str='Crypto Recovery Scanner'
    database_url:str='postgresql+psycopg://recovery:recovery@db:5432/recovery'
    ethereum_rpc_url:str='https://cloudflare-eth.com'; ethereum_rpc_fallbacks:str=''
    base_rpc_url:str='https://mainnet.base.org'; base_rpc_fallbacks:str=''
    arbitrum_rpc_url:str='https://arb1.arbitrum.io/rpc'; arbitrum_rpc_fallbacks:str=''
    optimism_rpc_url:str='https://mainnet.optimism.io'; optimism_rpc_fallbacks:str=''
    polygon_rpc_url:str='https://polygon-rpc.com'; polygon_rpc_fallbacks:str=''
    bnb_rpc_url:str='https://bsc-dataseed.binance.org'; bnb_rpc_fallbacks:str=''
    ownership_challenge_ttl_seconds:int=600
    index_interval_seconds:int=15
    index_confirmations:int=12
    index_batch_size:int=5
    jwt_secret:str='CHANGE_ME_TO_A_RANDOM_32_BYTE_SECRET'
    access_token_minutes:int=60
    stripe_secret_key:str=''
    stripe_webhook_secret:str=''
    stripe_price_report_id:str=''
    stripe_success_url:str='http://localhost:8000/?payment=success'
    stripe_cancel_url:str='http://localhost:8000/?payment=cancelled'
    admin_api_key:str=''
    report_price_cents:int=2900
    def rpc_for(self,chain_id): return {1:self.ethereum_rpc_url,8453:self.base_rpc_url,42161:self.arbitrum_rpc_url,10:self.optimism_rpc_url,137:self.polygon_rpc_url,56:self.bnb_rpc_url}.get(chain_id)
    def rpc_fallbacks_for(self,chain_id): return {1:self.ethereum_rpc_fallbacks,8453:self.base_rpc_fallbacks,42161:self.arbitrum_rpc_fallbacks,10:self.optimism_rpc_fallbacks,137:self.polygon_rpc_fallbacks,56:self.bnb_rpc_fallbacks}.get(chain_id,'')
@lru_cache
def get_settings(): return Settings()
settings=get_settings
