from datetime import datetime, timezone
from web3 import Web3
from web3.exceptions import TransactionNotFound

TRANSFER_TOPIC=Web3.keccak(text='Transfer(address,address,uint256)').hex().lower()

class ChainClient:
    def __init__(self,rpc_url): self.w3=Web3(Web3.HTTPProvider(rpc_url))
    def connected(self): return self.w3.is_connected()
    def bundle(self,h):
        if not self.connected(): raise RuntimeError('RPC endpoint is not reachable')
        try: tx=self.w3.eth.get_transaction(h); receipt=self.w3.eth.get_transaction_receipt(h)
        except TransactionNotFound: raise ValueError('Transaction not found')
        return tx,receipt,self.w3.eth.get_block(tx['blockNumber'])
    def is_contract(self,a): return len(self.w3.eth.get_code(a))>0
    def transfers(self,receipt):
        out=[]
        for log in receipt['logs']:
            t=log['topics']
            if len(t)!=3 or t[0].hex().lower()!=TRANSFER_TOPIC: continue
            out.append({'token':Web3.to_checksum_address(log['address']),'sender':Web3.to_checksum_address('0x'+t[1].hex()[-40:]),'recipient':Web3.to_checksum_address('0x'+t[2].hex()[-40:]),'amount_raw':int.from_bytes(bytes(log['data']),'big'),'log_index':int(log['logIndex'])})
        return out
    @staticmethod
    def block_time(block): return datetime.fromtimestamp(int(block['timestamp']),timezone.utc)
