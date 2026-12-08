"""O que a Tabela comercial das vendedoras oferece — e, por isso, o que os filtros mostram.

Decisão do Matias (15/10/2026): a busca de produtos da cotação ("+ Adicionar produto"), a consulta
de preço da calculadora e a página Produtos mostram SÓ o que está na tabela comercial vigente. O
resto do catálogo continua existindo e funcionando — cotação antiga (o item aponta para o produto
pelo id), administração (que continua com o catálogo inteiro) e calculadora (medida personalizada)
—, só não aparece no filtro.

A lista é a da tabela publicada, por `sku_key` (a identidade do SKU, igual em qualquer banco).
Gerada por `gerar_tabela_app.py` (gerador da tabela, fora do Git) a partir da mesma fonte que
montou a tabela. **Não editar à mão** — tabela nova, lista nova.
"""

VERSAO = "15/10/2026 — rev. 5"

#: sku_key → código da tabela (187 itens; os "CALC · …" são os itens calculados da tabela,
#: gravados no catálogo pelo mesmo caminho da calculadora)
SKUS = {'KTC · Bathrobe · L · — · 0/100 · plain · BR-001 · amostra 34': 'BR-001',
 'KTC · Bathrobe · L · — · 100/0 · plain · BR-003 · amostra 32': 'BR-003',
 'KTC · Bathrobe · L · 240 g/m² · 100/0 · plain · BR-008 · amostra 31': 'BR-008',
 'KTC · Bathrobe · 2XL · 240 g/m² · 100/0 · plain · BR-019 · amostra 30': 'BR-019',
 'KTC · Bathrobe · Unisize · 160 g/m² · 0/85 · plain · BR-028 · amostra 35': 'BR-028',
 'KTC · Pillow Case · 250TC Sateen CVC 70/30 plain · oxford 5 cm + aba 20 · 2 abas · 50x70': 'E01',
 'KTC · Pillow Case · 250TC Sateen CVC 70/30 plain · oxford 5 cm + aba 20 · 3 abas · 50x70': 'E02',
 'KTC · Pillow Case · 250TC Sateen CVC 70/30 plain · sem abas (faturada como oxford na PI) · 50x70': 'E03',
 'KTC · Pillow Case · 250TC Sateen CVC 70/30 plain · oxford 5 cm + aba 20 · 2 abas · 50x90': 'E04',
 'KTC · Pillow Case · 250TC Sateen CVC 70/30 plain · oxford 5 cm + aba 20 · 3 abas · 50x90': 'E05',
 'KTC · Pillow Case · 250TC Sateen CVC 70/30 plain · oxford 5 cm + aba 20 · 4 abas · 50x90': 'E06',
 'KTC · Duvet Cover · 250TC Sateen CVC 70/30 plain · 270x275 (pedido 270x275; KTC fatura 270x265)': 'E07',
 'KTC · Duvet Cover · 300TC Sateen 100% algodão plain · 270x275 (pedido 270x275; KTC fatura 270x265)': 'E08',
 'KTC · Bathrobe · waffle 240 g/m² · kimono · XL': 'E09',
 'ELIS · Blanket · 180x220 · Boa Noite Casal · xadrez preto/branco/cinza · 600 g/m²': 'N10',
 'CALC · Pool Towel · 90x170 · 600 GSM · stripe · 100/0': 'N13',
 'DAUNE · Travesseiros · Visco poliuretano · 50x70': 'N14',
 'DAUNE · Travesseiros · Látex poliuretano · 50x70': 'N15',
 'KTC · Bathrobe · velour 420 g/m² · gola xale · XXL': 'N16',
 'KTC · Bathrobe · M · 420 g/m² · 100/0 · plain · BR-002 · amostra 29': 'N17',
 'Waffle Velour Bathrobe  ·  L · 420 GSM · 100% algodão': 'N18',
 'Waffle Velour Bathrobe XL  ·  XL · 420 GSM · 100% algodão · shawl collar': 'N19',
 'KTC · Bathrobe · waffle velour 420 g/m² · gola xale · XXL': 'N20',
 'KTC · Bathrobe · waffle piqué 240 g/m² · gola xale em velour · M': 'N21',
 'KTC · Bathrobe · waffle piqué 240 g/m² · gola xale em velour · L': 'N22',
 'KTC · Bathrobe · waffle piqué 240 g/m² · gola xale em velour · XL': 'N23',
 'KTC · Bathrobe · waffle 240 g/m² · kimono · M': 'N24',
 'KTC · Bathrobe · waffle 240 g/m² · kimono · XXL': 'N25',
 'KTC · Bathrobe · jacquard sateen texturizado · vivo preto · kimono · M': 'N26',
 'KTC · Bathrobe · jacquard sateen texturizado · vivo preto · kimono · XL': 'N27',
 'KTC · Bathrobe · jacquard sateen texturizado · vivo preto · kimono · XXL': 'N28',
 'KTC · Bathrobe · microfibra com forro fleece · kimono · M': 'N29',
 'KTC · Bathrobe · microfibra com forro fleece · kimono · XL': 'N30',
 'KTC · Bathrobe · microfibra com forro fleece · kimono · XXL': 'N31',
 'KTC · Bathrobe · spa 85% poliéster/15% nylon 160 g + forro jacquard algodão 110 g · gola xale · M': 'N32',
 'KTC · Bathrobe · spa 85% poliéster/15% nylon 160 g + forro jacquard algodão 110 g · gola xale · L': 'N33',
 'KTC · Bathrobe · spa 85% poliéster/15% nylon 160 g + forro jacquard algodão 110 g · gola xale · XL': 'N34',
 'KTC · Bathrobe · spa 85% poliéster/15% nylon 160 g + forro jacquard algodão 110 g · gola xale · XXL': 'N35',
 'DAUNE · Protetor Colchão · Matelassado com alça · 100x200': 'N36',
 'DAUNE · Protetor Colchão · Matelassado com alça · 160x200': 'N37',
 'DAUNE · Protetor Colchão · Matelassado com alça · 180x200': 'N38',
 'DAUNE · Protetor Colchão · Matelassado com alça · 200x200': 'N39',
 'DAUNE · Protetor Colchão · Matelassado com slip · 100x200': 'N40',
 'DAUNE · Topper Colchão · 90% penas 10% plumas · 103x203': 'N41',
 'DAUNE · Topper Colchão · 90% penas 10% plumas · 163x203': 'N42',
 'DAUNE · Topper Colchão · 90% penas 10% plumas · 183x203': 'N43',
 'DAUNE · Topper Colchão · 90% penas 10% plumas · 193x203': 'N44',
 'DAUNE · Topper Colchão · 100% fibras de poliéster · 103x203': 'N45',
 'DAUNE · Topper Colchão · 100% fibras de poliéster · 163x203': 'N46',
 'DAUNE · Topper Colchão · 100% fibras de poliéster · 183x203': 'N47',
 'DAUNE · Topper Colchão · 100% fibras de poliéster · 193x203': 'N48',
 'DECOR_TRICOT · Capa de almofada · medida a definir': 'N52',
 'KTC · Bath Towel · 550 g/m² · 90/10 · 86x150': 'P001',
 'KTC · Hand Towel · 550 g/m² · 90/10 · 50x85': 'P002',
 'Bath Mat 50x80 750g  ·  50x80 · 750 GSM · 100% algodão': 'P003',
 'Oversized Bath Towel 90x160 650g  ·  90x160 · 650 GSM · 100% algodão': 'P004',
 'Hand Towel 50x85 650g  ·  50x85 · 650 GSM · 100% algodão': 'P005',
 'Bath Mat 50x80 950g  ·  50x80 · 950 GSM · 100% algodão': 'P006',
 'Plain Bathrobe  ·  L · 420 GSM · 100% algodão': 'P014',
 'Plain Velour Bathrobe XL  ·  XL · 420 GSM · 100% algodão · shawl collar': 'P015',
 'Pool Towel 90x170 550g Taupe  ·  90x170 · 550 GSM · 100% algodão · taupe': 'P016',
 'DAUNE · Travesseiros · 100% plumas de ganso · 50x70': 'P017',
 'DAUNE · Travesseiros · 100% plumas de ganso · 50x90': 'P018',
 'DAUNE · Travesseiros · 50% plumas 50% penas de ganso · 50x70': 'P019',
 'DAUNE · Travesseiros · 50% plumas 50% penas de ganso · 50x90': 'P020',
 'DAUNE · Travesseiros · Camara dupla 70% penas 30% plumas · 50x70': 'P021',
 'DAUNE · Travesseiros · Camara dupla 70% penas 30% plumas · 50x90': 'P022',
 'DAUNE · Travesseiros · 233 fios 100% fibras de poliester · 50x70': 'P023',
 'DAUNE · Travesseiros · 233 fios 100% fibras de poliester · 50x90': 'P024',
 'DAUNE · Travesseiros · Toque de plumas 100% poliester · 50x70': 'P025',
 'DAUNE · Travesseiros · Toque de plumas 100% poliester · 50x90': 'P026',
 'DAUNE · Topper Colchão · 90% penas 10% plumas · 203x203': 'P031',
 'DAUNE · Topper Colchão · 100% fibras de poliéster · 203x203': 'P036',
 'DAUNE · Edredom · 100% plumas de ganso · 180 g · 190x260': 'P037',
 'DAUNE · Edredom · 100% plumas de ganso · 180 g · 250x260': 'P038',
 'DAUNE · Edredom · 100% plumas de ganso · 180 g · 270x265': 'P039',
 'DAUNE · Edredom · 100% plumas de ganso · 180 g · 285x265': 'P040',
 'DAUNE · Edredom · 100% plumas de ganso · 180 g · 290x260': 'P041',
 'DAUNE · Edredom · 100% fibras de poliéster · 180 g · 190x260': 'P042',
 'DAUNE · Edredom · 100% fibras de poliéster · 180 g · 250x260': 'P043',
 'DAUNE · Edredom · 100% fibras de poliéster · 180 g · 270x265': 'P044',
 'DAUNE · Edredom · 100% fibras de poliéster · 180 g · 285x265': 'P045',
 'DAUNE · Edredom · 100% fibras de poliéster · 180 g · 290x260': 'P046',
 'DAUNE · Edredom · 100% plumas de ganso · 250 g · 190x260': 'P047',
 'DAUNE · Edredom · 100% plumas de ganso · 250 g · 250x260': 'P048',
 'DAUNE · Edredom · 100% plumas de ganso · 250 g · 270x265': 'P049',
 'DAUNE · Edredom · 100% plumas de ganso · 250 g · 285x265': 'P050',
 'DAUNE · Edredom · 100% plumas de ganso · 250 g · 290x260': 'P051',
 'DAUNE · Edredom · 100% fibras de poliéster · 250 g · 190x260': 'P052',
 'DAUNE · Edredom · 100% fibras de poliéster · 250 g · 250x260': 'P053',
 'DAUNE · Edredom · 100% fibras de poliéster · 250 g · 270x265': 'P054',
 'DAUNE · Edredom · 100% fibras de poliéster · 250 g · 285x265': 'P055',
 'DAUNE · Edredom · 100% fibras de poliéster · 250 g · 290x260': 'P056',
 'DAUNE · Protetor de Fronha · 100% algodâo 200 fios · 50x70': 'P057',
 'DAUNE · Protetor de Fronha · 100% algodâo 200 fios · 50x90': 'P058',
 'DAUNE · Protetor Colchão · Matelassado com alça · 193x203': 'P062',
 'DAUNE · Protetor Colchão · Matelassado com slip · 160x200': 'P065',
 'DAUNE · Protetor Colchão · Matelassado com slip · 180x200': 'P066',
 'DAUNE · Protetor Colchão · Matelassado com slip · 193x203': 'P067',
 'DAUNE · Protetor Colchão · Matelassado com slip · 200x200': 'P068',
 'CALC · Top Sheet · 190x250 · 400TC Sateen 100% Cotton · plain': 'P069',
 'CALC · Bottom Sheet · 200x290 · 400TC Sateen 100% Cotton · plain': 'P070',
 'CALC · Top Sheet · 240x250 · 400TC Sateen 100% Cotton · plain': 'P071',
 'CALC · Bottom Sheet · 250x290 · 400TC Sateen 100% Cotton · plain': 'P072',
 'CALC · Top Sheet · 260x250 · 400TC Sateen 100% Cotton · plain': 'P073',
 'KTC · Bottom Sheet · 400TC Sateen 100% algodão plain · 280x290': 'P074',
 'CALC · Top Sheet · 275x250 · 400TC Sateen 100% Cotton · plain': 'P075',
 'CALC · Bottom Sheet · 285x295 · 400TC Sateen 100% Cotton · plain': 'P076',
 'CALC · Duvet Cover · 285x265 · 400TC Sateen 100% Cotton · plain': 'P077',
 'CALC · Top Sheet · 300x250 · 400TC Sateen 100% Cotton · plain': 'P078',
 'CALC · Bottom Sheet · 300x310 · 400TC Sateen 100% Cotton · plain': 'P079',
 'CALC · Duvet Cover · 290x260 · 400TC Sateen 100% Cotton · plain': 'P080',
 'KTC · Top Sheet · 300TC Sateen 100% algodão plain · 190x250': 'P081',
 'KTC · Bottom Sheet · 300TC Sateen 100% algodão plain · 200x290': 'P082',
 'KTC · Duvet Cover · 300TC Sateen 100% algodão plain · 190x260': 'P083',
 'KTC · Top Sheet · 300TC Sateen 100% algodão plain · 240x250': 'P084',
 'KTC · Bottom Sheet · 300TC Sateen 100% algodão plain · 250x290': 'P085',
 'KTC · Duvet Cover · 300TC Sateen 100% algodão plain · 250x260': 'P086',
 'KTC · Top Sheet · 300TC Sateen 100% algodão plain · 260x250': 'P087',
 'KTC · Bottom Sheet · 300TC Sateen 100% algodão plain · 280x290': 'P088',
 'CALC · Top Sheet · 275x250 · 300TC Sateen 100% Cotton · plain': 'P090',
 'CALC · Bottom Sheet · 285x295 · 300TC Sateen 100% Cotton · plain': 'P091',
 'CALC · Duvet Cover · 285x265 · 300TC Sateen 100% Cotton · plain': 'P092',
 'CALC · Top Sheet · 300x250 · 300TC Sateen 100% Cotton · plain': 'P093',
 'CALC · Bottom Sheet · 300x310 · 300TC Sateen 100% Cotton · plain': 'P094',
 'CALC · Duvet Cover · 290x260 · 300TC Sateen 100% Cotton · plain': 'P095',
 'CALC · Top Sheet · 190x250 · 300TC Sateen CVC 70/30 · plain': 'P096',
 'CALC · Bottom Sheet · 200x290 · 300TC Sateen CVC 70/30 · plain': 'P097',
 'CALC · Duvet Cover · 190x260 · 300TC Sateen CVC 70/30 · plain': 'P098',
 'CALC · Top Sheet · 240x250 · 300TC Sateen CVC 70/30 · plain': 'P099',
 'CALC · Bottom Sheet · 250x290 · 300TC Sateen CVC 70/30 · plain': 'P100',
 'CALC · Duvet Cover · 250x260 · 300TC Sateen CVC 70/30 · plain': 'P101',
 'CALC · Top Sheet · 260x250 · 300TC Sateen CVC 70/30 · plain': 'P102',
 'CALC · Bottom Sheet · 280x290 · 300TC Sateen CVC 70/30 · plain': 'P103',
 'CALC · Duvet Cover · 270x265 · 300TC Sateen CVC 70/30 · plain': 'P104',
 'CALC · Top Sheet · 275x250 · 300TC Sateen CVC 70/30 · plain': 'P105',
 'CALC · Bottom Sheet · 285x295 · 300TC Sateen CVC 70/30 · plain': 'P106',
 'CALC · Duvet Cover · 285x265 · 300TC Sateen CVC 70/30 · plain': 'P107',
 'CALC · Top Sheet · 300x250 · 300TC Sateen CVC 70/30 · plain': 'P108',
 'CALC · Bottom Sheet · 300x310 · 300TC Sateen CVC 70/30 · plain': 'P109',
 'CALC · Duvet Cover · 290x260 · 300TC Sateen CVC 70/30 · plain': 'P110',
 'KTC · Top Sheet · 250TC Sateen CVC 70/30 plain · 190x250': 'P111',
 'KTC · Bottom Sheet · 250TC Sateen CVC 70/30 plain · 200x290': 'P112',
 'KTC · Duvet Cover · 250TC Sateen CVC 70/30 plain · 190x260': 'P113',
 'KTC · Top Sheet · 250TC Sateen CVC 70/30 plain · 240x250': 'P114',
 'KTC · Bottom Sheet · 250TC Sateen CVC 70/30 plain · 250x290': 'P115',
 'KTC · Duvet Cover · 250TC Sateen CVC 70/30 plain · 250x260': 'P116',
 'KTC · Top Sheet · 250TC Sateen CVC 70/30 plain · 260x250': 'P117',
 'KTC · Bottom Sheet · 250TC Sateen CVC 70/30 plain · 280x290': 'P118',
 'KTC · Top Sheet · 250TC Sateen CVC 70/30 plain · 275x250': 'P120',
 'KTC · Bottom Sheet · 250TC Sateen CVC 70/30 plain · 285x295': 'P121',
 'KTC · Duvet Cover · 250TC Sateen CVC 70/30 plain · 285x265': 'P122',
 'KTC · Top Sheet · 250TC Sateen CVC 70/30 plain · 300x250': 'P123',
 'KTC · Bottom Sheet · 250TC Sateen CVC 70/30 plain · 300x310': 'P124',
 'KTC · Duvet Cover · 250TC Sateen CVC 70/30 plain · 290x260': 'P125',
 'DECOR_TRICOT · Peseira · RELEVO · 0,60x1,90': 'P149',
 'DECOR_TRICOT · Peseira · RELEVO · 0,60x2,40': 'P150',
 'DECOR_TRICOT · Peseira · RELEVO · 0,60x2,70': 'P151',
 'DECOR_TRICOT · Peseira · RELEVO · 0,60x2,85': 'P152',
 'DECOR_TRICOT · Peseira · SOFIA · 0,60x1,90': 'P153',
 'DECOR_TRICOT · Peseira · SOFIA · 0,60x2,40': 'P154',
 'DECOR_TRICOT · Peseira · SOFIA · 0,60x2,70': 'P155',
 'DECOR_TRICOT · Peseira · SOFIA · 0,60x2,85': 'P156',
 'DECOR_TRICOT · Peseira · AREZZO · 0,60x1,90': 'P157',
 'DECOR_TRICOT · Peseira · AREZZO · 0,60x2,40': 'P158',
 'DECOR_TRICOT · Peseira · AREZZO · 0,60x2,70': 'P159',
 'DECOR_TRICOT · Peseira · AREZZO · 0,60x2,85': 'P160',
 'DECOR_TRICOT · Peseira · SISSI · 0,60x1,90': 'P161',
 'DECOR_TRICOT · Peseira · SISSI · 0,60x2,40': 'P162',
 'DECOR_TRICOT · Peseira · SISSI · 0,60x2,70': 'P163',
 'DECOR_TRICOT · Peseira · SISSI · 0,60x2,85': 'P164',
 'KTC · Blanket · Softcozy 100% poliéster fleece 310 g/m² · caramelo · 180x230': 'R024',
 'KTC · Blanket · Softcozy 100% poliéster fleece 310 g/m² · caramelo · 250x230': 'R025',
 'KTC · Blanket · Softcozy 100% poliéster fleece 310 g/m² · caramelo · 290x230': 'R026',
 'KTC · Bathrobe · velour 420 g/m² · gola xale · M': 'R032',
 'KTC · Pillow Case · 300TC Sateen 100% algodão plain · oxford 5 cm + aba 20 · 2 abas · 50x70': 'R197',
 'KTC · Pillow Case · 300TC Sateen 100% algodão plain · oxford 5 cm + aba 20 · 2 abas · 50x90': 'R198',
 'KTC · Pillow Case · 300TC Sateen 100% algodão plain · oxford 5 cm + aba 20 · 3 abas · 50x70': 'R199',
 'KTC · Pillow Case · 300TC Sateen 100% algodão plain · oxford 5 cm + aba 20 · 3 abas · 50x90': 'R200',
 'KTC · Pillow Case · 300TC Sateen 100% algodão plain · oxford 5 cm + aba 20 · 4 abas · 50x70': 'R201',
 'KTC · Pillow Case · 300TC Sateen 100% algodão plain · oxford 5 cm + aba 20 · 4 abas · 50x90': 'R202',
 'KTC · Pillow Case · 400TC Sateen 100% algodão plain · oxford 5 cm + aba 20 · 2 abas · 50x70': 'R203',
 'KTC · Pillow Case · 400TC Sateen 100% algodão plain · oxford 5 cm + aba 20 · 2 abas · 50x90': 'R204',
 'CALC · Pillow Case · 50x70 · 400TC Sateen 100% Cotton · plain · 3 abas · flap 20 cm': 'R205',
 'CALC · Pillow Case · 50x90 · 400TC Sateen 100% Cotton · plain · 3 abas · flap 20 cm': 'R206',
 'CALC · Pillow Case · 50x70 · 400TC Sateen 100% Cotton · plain · 4 abas · flap 20 cm': 'R207',
 'CALC · Pillow Case · 50x90 · 400TC Sateen 100% Cotton · plain · 4 abas · flap 20 cm': 'R208'}


#: 10/11/2026 (pedido do Matias: "pode colocar no sistema o que tem na tabela e não tem lá"): os itens da
#: cotação KTC ANARA20102026 (20/10/2026) que entraram na Tabela de preços do sistema — tapetes de banheiro
#: (N53–N57) e 600 fios 100% algodão (N58–N80). Os SKUs são gravados por
#: `app/catalogo_tabela.py` (Admin → /admin/catalogo-tabela; mesma fonte: `app/ktc_20_10_2026_itens.json`). A próxima revisão da planilha
#: (REV6) precisa trazê-los; até lá, a lista da REV5 é estendida aqui.
SKUS_KTC_20_10 = {'KTC · Bath Mat · 2050 g/m² · 100/0 · borda em relevo · 53x53': 'N53',
 'KTC · Bath Mat · 2050 g/m² · 100/0 · borda em relevo · 53x69': 'N54',
 'KTC · Bath Mat · 2050 g/m² · 100/0 · borda em relevo · 61x91': 'N55',
 'KTC · Bath Mat · 2050 g/m² · 100/0 · borda em relevo · 69x122': 'N56',
 'KTC · Bath Mat · 2050 g/m² · 100/0 · borda em relevo · 76x127': 'N57',
 'KTC · Top Sheet · 600TC Sateen 100% Cotton plain · 190x250': 'N58',
 'KTC · Bottom Sheet · 600TC Sateen 100% Cotton plain · 200x290': 'N59',
 'KTC · Duvet Cover · 600TC Sateen 100% Cotton plain · 190x260': 'N60',
 'KTC · Top Sheet · 600TC Sateen 100% Cotton plain · 240x250': 'N61',
 'KTC · Bottom Sheet · 600TC Sateen 100% Cotton plain · 250x290': 'N62',
 'KTC · Duvet Cover · 600TC Sateen 100% Cotton plain · 250x260': 'N63',
 'KTC · Top Sheet · 600TC Sateen 100% Cotton plain · 260x250': 'N64',
 'KTC · Bottom Sheet · 600TC Sateen 100% Cotton plain · 280x290': 'N65',
 'KTC · Duvet Cover · 600TC Sateen 100% Cotton plain · 270x265': 'N66',
 'KTC · Top Sheet · 600TC Sateen 100% Cotton plain · 275x250': 'N67',
 'KTC · Bottom Sheet · 600TC Sateen 100% Cotton plain · 285x295': 'N68',
 'KTC · Duvet Cover · 600TC Sateen 100% Cotton plain · 285x265': 'N69',
 'KTC · Top Sheet · 600TC Sateen 100% Cotton plain · 300x250': 'N70',
 'KTC · Bottom Sheet · 600TC Sateen 100% Cotton plain · 300x310': 'N71',
 'KTC · Duvet Cover · 600TC Sateen 100% Cotton plain · 290x260': 'N72',
 'KTC · Pillow Case · 600TC Sateen 100% Cotton plain · standard · flap 20 cm · 50x70': 'N73',
 'KTC · Pillow Case · 600TC Sateen 100% Cotton plain · 2 abas · flap 20 cm · 50x70': 'N74',
 'KTC · Pillow Case · 600TC Sateen 100% Cotton plain · 3 abas · flap 20 cm · 50x70': 'N75',
 'KTC · Pillow Case · 600TC Sateen 100% Cotton plain · 4 abas · flap 20 cm · 50x70': 'N76',
 'KTC · Pillow Case · 600TC Sateen 100% Cotton plain · standard · flap 20 cm · 50x90': 'N77',
 'KTC · Pillow Case · 600TC Sateen 100% Cotton plain · 2 abas · flap 20 cm · 50x90': 'N78',
 'KTC · Pillow Case · 600TC Sateen 100% Cotton plain · 3 abas · flap 20 cm · 50x90': 'N79',
 'KTC · Pillow Case · 600TC Sateen 100% Cotton plain · 4 abas · flap 20 cm · 50x90': 'N80'}

#: 07/12/2026 (pedido do Matias: "colocar preços das almofadas de tricot, que estão sem"): a capa de almofada de tricô
#: da Decor, que estava na tabela como N52 "medida a definir" (sob consulta), vira 8 itens com preço — 4 tramas × 35x50
#: e 30x40, orçamento Decor "ORÇAMENTO ANARA - 191026". A N52 sai da tabela (o SKU continua no catálogo, fora da busca).
#: SKUs gravados por `app/catalogo_tabela.py` (dados: `app/decor_almofadas_2026_12_07.json`).
SKUS_DECOR_ALMOFADAS = {'DECOR_TRICOT · Capa de almofada · RELEVO · 35x50': 'N81',
 'DECOR_TRICOT · Capa de almofada · RELEVO · 30x40': 'N82',
 'DECOR_TRICOT · Capa de almofada · SOFIA · 35x50': 'N83',
 'DECOR_TRICOT · Capa de almofada · SOFIA · 30x40': 'N84',
 'DECOR_TRICOT · Capa de almofada · AREZZO · 35x50': 'N85',
 'DECOR_TRICOT · Capa de almofada · AREZZO · 30x40': 'N86',
 'DECOR_TRICOT · Capa de almofada · SISSI · 35x50': 'N87',
 'DECOR_TRICOT · Capa de almofada · SISSI · 30x40': 'N88'}
#: 08/12/2026 (pedido da Silvana, preços no WhatsApp; colchas a câmbio 5,75 por escolha do Matias): Daune — travesseiro
#: 100% penas 50x70/50x90 (N89/N90), protetor matelassado com slip 1,40x2,00 (N49, que estava sob consulta), pillow top
#: 1,43x2,03 penas/fibra (N91/N92); KTC — colchas waffle e basket weave e mantas térmicas (N93–N100, cotação
#: ANARA24112026). SKUs gravados por `app/catalogo_tabela.py` (dados: `app/tabela_itens_2026_12_08.json`).
SKUS_ITENS_2026_12_08 = {'DAUNE · Travesseiros · 100% penas · 50x70': 'N89',
 'DAUNE · Travesseiros · 100% penas · 50x90': 'N90',
 'DAUNE · Protetor Colchão · Matelassado com slip · 140x200': 'N49',
 'DAUNE · Topper Colchão · 90% penas 10% plumas · 143x203': 'N91',
 'DAUNE · Topper Colchão · 100% fibras de poliéster · 143x203': 'N92',
 'KTC · Blanket · 100% Cotton Waffle 360 g/m² · white · 180x245': 'N93',
 'KTC · Blanket · 100% Cotton Waffle 360 g/m² · white · 230x245': 'N94',
 'KTC · Blanket · 100% Cotton Waffle 360 g/m² · white · 270x245': 'N95',
 'KTC · Blanket · 100% Cotton Basket Weave 400 g/m² · white · 180x245': 'N96',
 'KTC · Blanket · 100% Cotton Basket Weave 400 g/m² · white · 230x245': 'N97',
 'KTC · Blanket · 100% Cotton Basket Weave 400 g/m² · white · 270x245': 'N98',
 'KTC · Blanket · 100% Cotton Thermal 400 g/m² · white · 185x230': 'N99',
 'KTC · Blanket · 100% Cotton Thermal 400 g/m² · white · 160x230': 'N100'}
SAIRAM_DA_TABELA = {'N52'}
SKUS = {k: c for k, c in {**SKUS, **SKUS_KTC_20_10, **SKUS_DECOR_ALMOFADAS, **SKUS_ITENS_2026_12_08}.items()
        if c not in SAIRAM_DA_TABELA}

def _normalizar(texto):
    return " ".join((texto or "").split())


_CHAVES = frozenset(_normalizar(k) for k in SKUS)
_CODIGO_POR_CHAVE = {_normalizar(k): c for k, c in SKUS.items()}


def codigo_do_produto(produto):
    """O código da tabela (P001, N58…) do produto, ou None se ele não está na tabela."""
    return _CODIGO_POR_CHAVE.get(_normalizar(getattr(produto, "sku_key", None)))


def na_tabela(produto) -> bool:
    """O produto está na tabela comercial vigente."""
    return _normalizar(getattr(produto, "sku_key", None)) in _CHAVES


def so_da_tabela(produtos):
    """Os produtos que estão na tabela, na ordem em que vieram."""
    return [p for p in produtos if na_tabela(p)]
