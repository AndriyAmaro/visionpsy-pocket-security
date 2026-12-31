import json, sys
sys.path.insert(0, 'src')
from boleto_check import conferir_boleto
gt = json.load(open('dataset/boletos/ground_truth.json'))
for g in gt:
    if g['arquivo'] in ('adulterado_005.png', 'adulterado_007.png'):
        r = conferir_boleto('dataset/boletos/' + g['arquivo'], g['esperado'])
        print(g['arquivo'], 'esperado=', g['esperado'])
        print('  lido:', r['campos'])
        print('  checks:', json.dumps(r['checks'], ensure_ascii=False))
        print('  veredito:', r['veredito'])
