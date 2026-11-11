from datetime import datetime
import json
from hashlib import sha256

def convertDictKeyVal(param):
    """

    :param :  [['LOVDIVISICODE', 'LOVDIVISIDESC'], [('Q0000', 'SMS OPERATIONAL')]]

    :type  :  list

    :return:  [{'lovdivisicode': 'Q0000', 'lovdivisidesc': 'SMS OPERATIONAL'}]
    """
    coll, data = param
    result = list()
    for value in data:
        new_item = {}
        for idx, key in enumerate(coll):
            # key = key.lower().replace('_','')
            key = key.lower()
            new_item.update({key: value[idx]})
        result.append(new_item)
    return result

