from datetime import datetime
from pydantic import BaseModel,Field
class AnalyzeRequest(BaseModel): chain_id:int; tx_hash:str=Field(min_length=66,max_length=100); claimant_address:str; expected_chain_id:int|None=None
class AnalyzeResponse(BaseModel): tx_hash:str; chain_id:int; destination:str|None; classification:str; confidence:float; evidence:list[str]; next_action:str; transaction_id:int; recovery_case_id:str; transfers:list[dict]
class ChallengeRequest(BaseModel): address:str; chain_id:int
class ChallengeResponse(BaseModel): address:str; chain_id:int; nonce:str; message:str; expires_at:datetime
class VerifyRequest(BaseModel): address:str; chain_id:int; nonce:str; signature:str
class VerifyResponse(BaseModel): valid:bool; address:str; chain_id:int
class WatchAddressRequest(BaseModel): chain_id:int; address:str; label:str|None=None
class WatchAddressResponse(BaseModel): id:int; chain_id:int; address:str; label:str|None; active:bool
class IndexRunResponse(BaseModel): chain_id:int; indexed:int; next_block:int; target:int
