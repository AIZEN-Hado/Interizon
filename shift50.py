from pairs49 import suite,json
POS=[' — the aroma is wonderful',' - mainly before work',', which helps me relax',
     ', now that I have tried it',' — my new favorite',', more than ever']
NEG=[' — forget I ever uttered that',' - reading a script aloud',', he alleged',
     ', she speculated',' — only in my novel',', or so people assume']
if __name__=='__main__':print(json.dumps(suite(POS,NEG)))
