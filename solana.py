from .base import ChainAdapter
class SolanaAdapter(ChainAdapter):
    family="solana"; chain_id=-1
    def get_transaction(self, tx_hash): raise NotImplementedError
    def get_transfers(self, tx_hash): raise NotImplementedError
    def is_contract(self,address): return False
    def validate_address(self,address): raise NotImplementedError
    def verify_message(self,address,message,signature): raise NotImplementedError
