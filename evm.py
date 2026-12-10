from datetime import datetime, timezone
from web3 import Web3
from web3.exceptions import TransactionNotFound
from eth_account import Account
from eth_account.messages import encode_defunct
from .base import ChainAdapter

TRANSFER_TOPIC = Web3.keccak(text="Transfer(address,address,uint256)").hex().lower()
ERC1155_SINGLE = Web3.keccak(text="TransferSingle(address,address,address,uint256,uint256)").hex().lower()
ERC1155_BATCH = Web3.keccak(text="TransferBatch(address,address,address,uint256[],uint256[])").hex().lower()

class EVMAdapter(ChainAdapter):
    family = "evm"
    def __init__(self, chain_id, rpc_url, fallback_urls=None):
        self.chain_id = chain_id
        urls = [rpc_url] + [u for u in (fallback_urls or []) if u and u != rpc_url]
        self.providers = [Web3(Web3.HTTPProvider(u, request_kwargs={"timeout": 15})) for u in urls]
        self.w3 = self.providers[0]
    def _call(self, fn):
        last = None
        for w3 in self.providers:
            try:
                if w3.is_connected():
                    self.w3 = w3
                    return fn(w3)
            except Exception as e: last = e
        raise RuntimeError(f"All RPC providers unavailable for chain {self.chain_id}: {last or 'no connection'}")
    def ensure_connected(self): self._call(lambda w3: True)
    def latest_block_number(self): return int(self._call(lambda w3: w3.eth.block_number))
    def get_block(self, number, full_transactions=False):
        b=self._call(lambda w3: w3.eth.get_block(number, full_transactions=full_transactions))
        return {"number":int(b["number"]),"hash":b["hash"].hex(),"parent_hash":b["parentHash"].hex(),"timestamp":datetime.fromtimestamp(int(b["timestamp"]),timezone.utc),"transactions":b["transactions"]}
    def get_transaction(self, tx_hash):
        def fetch(w3):
            tx=w3.eth.get_transaction(tx_hash); receipt=w3.eth.get_transaction_receipt(tx_hash); block=w3.eth.get_block(tx["blockNumber"])
            return {"hash":tx["hash"].hex(),"from":Web3.to_checksum_address(tx["from"]),"to":Web3.to_checksum_address(tx["to"]) if tx["to"] else None,"value":int(tx["value"]),"block_number":int(tx["blockNumber"]),"block_hash":block["hash"].hex(),"timestamp":datetime.fromtimestamp(int(block["timestamp"]),timezone.utc),"success":int(receipt["status"])==1,"receipt":receipt}
        try: return self._call(fetch)
        except TransactionNotFound: raise ValueError("Transaction not found")
    def get_transfers(self, tx_hash):
        b=self.get_transaction(tx_hash); return self.decode_receipt(b["receipt"])
    def decode_receipt(self, receipt):
        out=[]
        for log in receipt["logs"]:
            topics=[x.hex().lower() for x in log["topics"]]; data=bytes(log["data"])
            try:
                if len(topics)==3 and topics[0]==TRANSFER_TOPIC:
                    out.append({"token":Web3.to_checksum_address(log["address"]),"sender":Web3.to_checksum_address("0x"+topics[1][-40:]),"recipient":Web3.to_checksum_address("0x"+topics[2][-40:]),"amount_raw":int.from_bytes(data,"big"),"log_index":int(log["logIndex"]),"token_standard":"erc20","token_id":None})
                elif len(topics)==4 and topics[0]==TRANSFER_TOPIC:
                    out.append({"token":Web3.to_checksum_address(log["address"]),"sender":Web3.to_checksum_address("0x"+topics[1][-40:]),"recipient":Web3.to_checksum_address("0x"+topics[2][-40:]),"amount_raw":1,"log_index":int(log["logIndex"]),"token_standard":"erc721","token_id":int(topics[3],16)})
                elif topics and topics[0]==ERC1155_SINGLE and len(topics)==4:
                    vals=w3_abi_decode_uints(data,2); out.append({"token":Web3.to_checksum_address(log["address"]),"sender":Web3.to_checksum_address("0x"+topics[2][-40:]),"recipient":Web3.to_checksum_address("0x"+topics[3][-40:]),"amount_raw":vals[1],"log_index":int(log["logIndex"]),"token_standard":"erc1155","token_id":vals[0]})
                elif topics and topics[0]==ERC1155_BATCH and len(topics)==4:
                    ids, amounts=w3_abi_decode_uint_array_pair(data)
                    for j,(tid,amt) in enumerate(zip(ids,amounts)):
                        out.append({"token":Web3.to_checksum_address(log["address"]),"sender":Web3.to_checksum_address("0x"+topics[2][-40:]),"recipient":Web3.to_checksum_address("0x"+topics[3][-40:]),"amount_raw":amt,"log_index":int(log["logIndex"])*100000+j,"token_standard":"erc1155","token_id":tid})
            except Exception: continue
        return out
    def get_block_receipts(self, number):
        def fetch(w3):
            try: return w3.eth.get_block_receipts(number)
            except Exception:
                b=w3.eth.get_block(number, full_transactions=True); return [w3.eth.get_transaction_receipt(t["hash"]) for t in b["transactions"]]
        return self._call(fetch)
    def get_internal_transfers(self, tx_hash):
        def fetch(w3):
            provider=w3.provider
            result=provider.make_request("trace_transaction", [tx_hash])
            traces=result.get("result") if isinstance(result,dict) else None
            if traces is None: return []
            out=[]
            for i,t in enumerate(traces):
                action=t.get("action",{}); typ=action.get("callType",t.get("type",""))
                value=action.get("value", "0x0")
                if typ not in ("call","create","suicide"): continue
                try: value_i=int(value,16) if isinstance(value,str) else int(value)
                except Exception: value_i=0
                if value_i<=0 or not action.get("from") or not action.get("to"): continue
                out.append({"sender":Web3.to_checksum_address(action["from"]),"recipient":Web3.to_checksum_address(action["to"]),"value_raw":value_i,"trace_index":i,"trace_type":typ})
            return out
        try: return self._call(fetch)
        except Exception: return []
    def is_contract(self,address): return len(self._call(lambda w3: w3.eth.get_code(Web3.to_checksum_address(address))))>0
    def validate_address(self,address): return Web3.is_address(address)
    def verify_message(self,address,message,signature):
        try: return Account.recover_message(encode_defunct(text=message),signature=signature).lower()==address.lower()
        except Exception: return False

def w3_abi_decode_uints(data, count):
    if len(data) < 32*count: raise ValueError('short ABI data')
    return [int.from_bytes(data[i*32:(i+1)*32],'big') for i in range(count)]

def w3_abi_decode_uint_array_pair(data):
    if len(data)<64: raise ValueError('short ABI data')
    off_a=int.from_bytes(data[:32],'big'); off_b=int.from_bytes(data[32:64],'big')
    def arr(off):
        if off+32>len(data): raise ValueError('bad offset')
        n=int.from_bytes(data[off:off+32],'big'); start=off+32; end=start+32*n
        if end>len(data): raise ValueError('short array')
        return [int.from_bytes(data[i:i+32],'big') for i in range(start,end,32)]
    return arr(off_a),arr(off_b)
