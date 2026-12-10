from web3 import Web3
BURN={'0x0000000000000000000000000000000000000000','0x000000000000000000000000000000000000dead'}
def classify(*,source_chain,expected_chain,destination,claimant,destination_is_contract,custodian=None,custodian_recovery=False,successful=True):
 evidence=[]
 if not successful:return {'classification':'UNRECOVERABLE','confidence':.99,'recovery_method':None,'next_action':'No successful transfer was established.','evidence':['Transaction execution failed.']}
 if not destination:return {'classification':'UNKNOWN','confidence':.2,'recovery_method':None,'next_action':'Inspect internal/contract transaction paths.','evidence':['Transaction has no ordinary destination.']}
 destination=Web3.to_checksum_address(destination); claimant=Web3.to_checksum_address(claimant)
 if destination.lower() in BURN:return {'classification':'UNRECOVERABLE','confidence':.99,'recovery_method':None,'next_action':'No ordinary wallet recovery path exists for a burn address.','evidence':['Destination is a known burn/dead address.']}
 if destination.lower()==claimant.lower():
  evidence.append('Destination matches claimant address.')
  if expected_chain and expected_chain!=source_chain:
   evidence.append(f'Source chain is {source_chain}; expected chain is {expected_chain}.')
   return {'classification':'POSSIBLE_WRONG_NETWORK','confidence':.87,'recovery_method':'wallet_access_on_source_chain','next_action':'Review the destination account on the source chain using the wallet that controls it.','evidence':evidence}
  return {'classification':'SELF_CONTROLLED','confidence':.99,'recovery_method':'wallet_access','next_action':'Access the asset on the chain where it was actually sent.','evidence':evidence}
 if expected_chain and expected_chain!=source_chain:
  evidence += [f'Source chain is {source_chain}; expected chain is {expected_chain}.','Destination is a valid EVM address.']
  return {'classification':'POSSIBLE_WRONG_NETWORK','confidence':.74,'recovery_method':'verify_destination_control','next_action':'Verify control of the destination address before treating this as recoverable.','evidence':evidence}
 if custodian:
  evidence.append(f'Destination is labeled as {custodian}.')
  if custodian_recovery:return {'classification':'CUSTODIAN_RECOVERY','confidence':.95,'recovery_method':'custodian_recovery','next_action':'Use the custodian’s documented recovery process.','evidence':evidence}
  return {'classification':'CUSTODIAN_ESCALATION','confidence':.9,'recovery_method':'custodian_support','next_action':'Contact the custodian through its official support/recovery channel.','evidence':evidence}
 if destination_is_contract:return {'classification':'CONTRACT_DEPENDENT','confidence':.8,'recovery_method':'contract_review','next_action':'Inspect verified contract code and authorization before any recovery call.','evidence':['Destination is a smart contract.']}
 return {'classification':'RECIPIENT_CONTROL_REQUIRED','confidence':.6,'recovery_method':'recipient_cooperation','next_action':'Recovery requires cooperation from the destination controller.','evidence':['Destination is not identified as claimant-controlled or a known custodian.']}
