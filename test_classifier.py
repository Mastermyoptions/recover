from app.classifier import classify
A='0x0000000000000000000000000000000000000001'; B='0x0000000000000000000000000000000000000002'
def test_wrong_network(): assert classify(source_chain=1,expected_chain=8453,destination=A,claimant=A,destination_is_contract=False)['classification']=='POSSIBLE_WRONG_NETWORK'
def test_burn(): assert classify(source_chain=1,expected_chain=None,destination='0x000000000000000000000000000000000000dead',claimant=A,destination_is_contract=False)['classification']=='UNRECOVERABLE'
def test_contract(): assert classify(source_chain=1,expected_chain=None,destination=B,claimant=A,destination_is_contract=True)['classification']=='CONTRACT_DEPENDENT'
def test_recipient(): assert classify(source_chain=1,expected_chain=None,destination=B,claimant=A,destination_is_contract=False)['classification']=='RECIPIENT_CONTROL_REQUIRED'
