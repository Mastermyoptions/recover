from .evm import EVMAdapter
from ..config import get_settings

def adapter_for(chain_id):
    s=get_settings(); rpc=s.rpc_for(chain_id)
    if rpc:
        fallbacks=[x.strip() for x in s.rpc_fallbacks_for(chain_id).split(',') if x.strip()]
        return EVMAdapter(chain_id,rpc,fallbacks)
    raise ValueError(f"No enabled adapter for chain {chain_id}")
