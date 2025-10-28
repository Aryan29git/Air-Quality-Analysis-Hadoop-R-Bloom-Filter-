import pickle, hashlib
p='C:/Users/patil/OneDrive/Desktop/bda/locations_bloom.pkl'
try:
    data=pickle.load(open(p,'rb'))
except Exception as e:
    print('Failed to load bloom:', e)
    raise
size=data['size']; hc=data['hash_count']; bits=bytearray(data['bits'])

def hashes(item):
    for i in range(hc):
        h=hashlib.sha256(f"{item}-{i}".encode()).hexdigest()
        yield int(h,16)%size

def present(item):
    return all((bits[idx//8] & (1 << (idx % 8))) for idx in hashes(item))

for loc in ['Delhi','Mumbai','Chennai','Bhopal','Patna','Thiruvananthapuram','NonExistentCity']:
    print(loc, '->', 'probably present' if present(loc) else 'definitely not present')
