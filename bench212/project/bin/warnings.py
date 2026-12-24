import json
import sys

sys.path.insert(0, ".")
from kestrel.alerts import worst

print(worst(json.load(open(sys.argv[1]))))
