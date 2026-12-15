from .base import ChainAdapter
class BitcoinAdapter(ChainAdapter):
    family="bitcoin"; chain_id=0
    def get_transaction(self, tx_hash): raise NotImplementedError
    def get_transfers(self, tx_hash): raise NotImplementedError
    def is_contract(self,address): return False
    def validate_address(self,address): raise NotImplementedError
    def verify_message(self,address,message,signature): raise NotImplementedError
