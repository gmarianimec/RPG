# ---------------- Figurino de exemplo (papel=exemplo): um viajante genérico ----------------
# Jaqueta de lona verde-oliva aberta sobre camiseta creme, punhos mais escuros e remendos nos cotovelos; calça de sarja marrom com
# um bolso cargo em cada coxa; botas de amarrar de cano curto com a calça por cima. Cada peça é uma camada
# própria (camadas/*.py). Gerar com pano_pele_sob=1 (ver ../gera_exemplo.sh). Opções: cor_jaqueta, cor_camiseta, cor_calca, cor_bota.
print('figurino: exemplo (viajante)')
_DF = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_DF, 'figurino_comum.py')).read())
exec(open(os.path.join(_DF, 'camadas', 'calcas.py')).read()); _cc_barra_camisa()               # a barra da camiseta antes das camadas de cima
exec(open(os.path.join(_DF, 'camadas', 'tronco.py')).read())
_cor(M['camisa'], OPC.get('cor_jaqueta', '5E6B3A')); _cor(M['calca'], OPC.get('cor_calca', '6B5440'))
CR = {'jaqueta': M['camisa'], 'camiseta': _mat('camiseta_creme', OPC.get('cor_camiseta', 'E6DCC4'), 0.9), 'lapela': _mat('jaq_lapela', '4A5530', 0.8),
      'punho': _mat('jaq_punho', '465028', 0.8), 'remendo': _mat('jaq_remendo', '7A5E40', 0.9)}
cor_cabelo(OPC.get('cabelo', '3A2A1E'))

# ---- jaqueta aberta (camada de pano) sobre a camiseta ----
camiseta_cor(CR['camiseta'])
def _reg_jaq(c, wa, dg, dm):
    if wa > 0.35: return 'punho' if dm < 0.035 else 'jaqueta'
    return 'punho' if c.z < ZHt_max + 0.03 else 'jaqueta'
jaqueta('jaqueta', {'jaqueta': CR['jaqueta'], 'punho': CR['punho']}, regiao=_reg_jaq, folga=0.007, esp=0.004, forro=CR['lapela'],
        abre=0.05, quebra=1.15, abre_topo=0.08, lapela=0.045, entalhe=1.33, mat_lapela=CR['lapela'], gola='deitada', gola_alt=0.03,
        gola_cai=0.034, barra=ZHt_max, cortes_z=(ZHt_max + 0.03,), folga_braco=float(OPC.get('folga_braco', 0.25)))

# ---- remendos nos cotovelos (na manga da jaqueta) ----
exec(open(os.path.join(_DF, 'camadas', 'mangas.py')).read())
_cam0 = cam; cam = bpy.data.objects['pano_jaqueta']
MCo = _mat('remendo_costura', '4A3A28', 0.9)
for l_ in ('L', 'R'): remendo_cotovelo(l_, CR['remendo'], larg=0.07, alt=0.09, mat_costura=MCo, so_fora=True)
cam = _cam0

# ---- calça de sarja com bolsos cargo; botas de cano curto com a calça por cima ----
MLi = _mat('calca_linha', 'C8B48A', 0.9)
for l_ in ('L', 'R'): bolso_cargo(lado=l_, mat_linha=MLi)
exec(open(os.path.join(_DF, 'camadas', 'calcados.py')).read())
bota(cor=OPC.get('cor_bota', '5A4030'), cano='baixo', calca='fora', cadarco=True, gasto=0.4)
