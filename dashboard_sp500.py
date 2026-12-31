"""Dashboard técnico do S&P 500. Uso: python dashboard_sp500.py [--sp1500 para incluir S&P 400 e 600]  (--demo = dados fictícios)"""
import sys, io, json, datetime as dt, webbrowser, pathlib, urllib.request
import os, time, tempfile
MIN_SESSOES = 210
import numpy as np, pandas as pd
DEMO = "--demo" in sys.argv
ETF = {"Energy":"XLE","Materials":"XLB","Industrials":"XLI","Consumer Discretionary":"XLY","Consumer Staples":"XLP","Health Care":"XLV","Financials":"XLF","Information Technology":"XLK","Communication Services":"XLC","Utilities":"XLU","Real Estate":"XLRE"}

# Lista fixa. A classificação do índice prevalece sobre o setor de referência.
LISTA = {
    "NVDA": ('NVIDIA Corporation', 'Information Technology'),
    "TSM": ('Taiwan Semiconductor Manufacturing', 'Information Technology'),
    "SNDK": ('SanDisk Corporation', 'Information Technology'),
    "AMAT": ('Applied Materials Inc', 'Information Technology'),
    "GOOGL": ('Alphabet Inc Class A', 'Communication Services'),
    "AMZN": ('Amazon.com Inc', 'Consumer Discretionary'),
    "SKHY": ('SK hynix Inc', 'Information Technology'),
    "META": ('Meta Platforms Inc', 'Communication Services'),
    "ASML.AS": ('ASML Holding NV', 'Information Technology'),
    "AVGO": ('Broadcom Inc', 'Information Technology'),
    "PANW": ('Palo Alto Networks Inc', 'Information Technology'),
    "TGT": ('Target Corporation', 'Consumer Staples'),
    "MU": ('Micron Technology Inc', 'Information Technology'),
    "VRT": ('Vertiv Holdings Co', 'Industrials'),
    "MRVL": ('Marvell Technology Inc', 'Information Technology'),
    "IREN": ('IREN Ltd', 'Financials'),
    "GLW": ('Corning Incorporated', 'Information Technology'),
    "LITE": ('Lumentum Holdings Inc', 'Information Technology'),
    "VST": ('Vistra Energy Corp', 'Utilities'),
    "IONQ": ('IONQ Inc', 'Information Technology'),
    "QBTS": ('D Wave Quantum Inc', 'Information Technology'),
    "RGTI": ('Rigetti Computing Inc', 'Information Technology'),
    "PLTR": ('Palantir Technologies Inc', 'Information Technology'),
    "HOOD": ('Robinhood Markets Inc', 'Financials'),
    "LRCX": ('Lam Research Corp', 'Information Technology'),
    "TER": ('Teradyne Inc', 'Information Technology'),
    "INTC": ('Intel Corporation', 'Information Technology'),
    "IBM": ('International Business Machines', 'Information Technology'),
}

ADICIONAIS = {"ANT": ("Anthropic, PBC", "Information Technology"), "IMMR": ("Immersion Corporation", "Information Technology")}

# Watch List inicial, independente da lista fixa e da carteira pessoal.
WATCH80 = tuple(("CEG VST ASML.AS AMZN META IONQ PLTR BE GEV AVGO IBM VLO ANET TLN MSFT AMD STX QBTS TER GOOGL HOOD INTC VRT ETN SNDK MRVL LITE MPC AMAT TGT LRCX TSM MU IREN GLW NVDA RGTI SKHY ANT").split())
# Manter estes títulos disponíveis mesmo fora dos índices carregados.
ADICIONAIS.update({
    'CEG': ('Constellation Energy', 'Utilities'),
    'BE': ('Bloom Energy', 'Industrials'),
    'GEV': ('GE Vernova', 'Industrials'),
    'VLO': ('Valero Energy', 'Energy'),
    'ANET': ('Arista Networks', 'Information Technology'),
    'TLN': ('Talen Energy', 'Utilities'),
    'MSFT': ('Microsoft', 'Information Technology'),
    'AMD': ('Advanced Micro Devices', 'Information Technology'),
    'STX': ('Seagate Technology', 'Information Technology'),
    'ETN': ('Eaton Corporation', 'Industrials'),
    'MPC': ('Marathon Petroleum', 'Energy'),
})

TEMAS_2027 = {
    "NVDA": {
        "areas": ["IA & Aceleradores de Computação", "Centros de Dados"],
        "papel": "Crítica",
        "nota": "Padrão dominante em GPUs e interconexões para treino e inferência de IA."
    },
    "TSM": {
        "areas": ["Semicondutores Avançados", "IA & Aceleradores de Computação", "Centros de Dados"],
        "papel": "Crítica",
        "nota": "Maior fundição contratada global em nós avançados; gargalo estrutural de oferta."
    },
    "ASML.AS": {
        "areas": ["Semicondutores Avançados", "Equipamento de Fabrico (EUV)"],
        "papel": "Única",
        "nota": "Fornecedora única de sistemas de litografia EUV comerciais para nós de ponta."
    },
    "SNDK": {
        "areas": ["Memória & Armazenamento (NAND/SSD)", "Centros de Dados"],
        "papel": "Relevante",
        "nota": "Exposição a armazenamento flash para servidores e workloads de IA, com concorrência."
    },
    "AMAT": {
        "areas": ["Semicondutores Avançados", "Equipamento de Fabrico (WFE)"],
        "papel": "Crítica",
        "nota": "Peça central em deposição, gravação e materiais para fabs avançadas."
    },
    "GOOGL": {
        "areas": ["IA & Aceleradores de Computação", "Cloud & Infraestrutura Digital"],
        "papel": "Relevante",
        "nota": "Ecossistema vertical (modelos, TPUs, Cloud, pesquisa), mas com concorrência intensa."
    },
    "AMZN": {
        "areas": ["Cloud & Infraestrutura Digital", "Centros de Dados", "Automação & Logística"],
        "papel": "Crítica",
        "nota": "Liderança em infraestrutura cloud (AWS) e logística automatizada de grande escala."
    },
    "SKHY": {
        "areas": ["Memória & Armazenamento (HBM/DRAM)", "IA & Aceleradores de Computação"],
        "papel": "Crítica",
        "nota": "Fornecimento crítico de memória HBM para aceleradores de IA, junto a rivais de oligopólio."
    },
    "META": {
        "areas": ["IA & Aceleradores de Computação", "Infraestrutura Social & Monetização"],
        "papel": "Relevante",
        "nota": "Forte capacidade de investimento em IA, sem exclusividade tecnológica na área."
    },
    "AVGO": {
        "areas": ["IA & Aceleradores de Computação", "Redes de Alta Velocidade", "Software Empresarial"],
        "papel": "Crítica",
        "nota": "Referência em ASICs personalizados de IA, switching de rede e infraestrutura."
    },
    "PANW": {
        "areas": ["Cibersegurança & Zero Trust", "Cloud & Infraestrutura Digital"],
        "papel": "Relevante",
        "nota": "Plataforma relevante de segurança em nuvem e rede, em mercado fragmentado e competitivo."
    },
    "TGT": {
        "areas": ["Consumo & Retalho Omnicanal"],
        "papel": "Participante",
        "nota": "Exposição cíclica ao consumo; não é crítica para o avanço estrutural das áreas."
    },
    "MU": {
        "areas": ["Memória & Armazenamento (HBM/DRAM)", "Centros de Dados"],
        "papel": "Relevante",
        "nota": "Um dos três grandes players globais de DRAM/NAND; relevância crescente em HBM."
    },
    "VRT": {
        "areas": ["Energia & Refrigeração para Data Centers", "Centros de Dados"],
        "papel": "Crítica",
        "nota": "Componente crítico em gestão térmica e energia de alta densidade para clusters de IA."
    },
    "MRVL": {
        "areas": ["Redes de Alta Velocidade", "IA & Aceleradores de Computação"],
        "papel": "Relevante",
        "nota": "Relevante em conectividade ótica/DSP e silício customizado para data centers."
    },
    "IREN": {
        "areas": ["Energia & Refrigeração para Data Centers", "Computação AI / HPC"],
        "papel": "Participante",
        "nota": "Capacidade energética ligada a HPC/IA, mas sem posição única ou gargalo exclusivo."
    },
    "GLW": {
        "areas": ["Redes de Alta Velocidade", "Centros de Dados", "Materiais Avançados"],
        "papel": "Crítica",
        "nota": "Fornecedor-chave de fibra ótica e interconexões de alta densidade para data centers."
    },
    "LITE": {
        "areas": ["Redes de Alta Velocidade", "Fotónica & Ótica"],
        "papel": "Relevante",
        "nota": "Peça importante em lasers e ótica para centros de dados, com concorrência global."
    },
    "VST": {
        "areas": ["Energia & Refrigeração para Data Centers", "Transição & Fiabilidade Elétrica"],
        "papel": "Relevante",
        "nota": "Geração elétrica relevante para carga base e contratos de data centers nos EUA."
    },
    "IONQ": {
        "areas": ["Computação Quântica"],
        "papel": "Participante",
        "nota": "Aposta emergente em computação quântica de iões aprisionados; ainda sem monopólio."
    },
    "QBTS": {
        "areas": ["Computação Quântica"],
        "papel": "Participante",
        "nota": "Abordagem de annealing quântico em nicho específico; sem posição crítica generalizada."
    },
    "RGTI": {
        "areas": ["Computação Quântica"],
        "papel": "Participante",
        "nota": "Desenvolvedor de hardware quântico supercondutor em fase inicial/competitiva."
    },
    "PLTR": {
        "areas": ["IA Aplicada & Software de Decisão", "Defesa & Dados Soberanos"],
        "papel": "Relevante",
        "nota": "Diferenciação em plataformas de dados e defesa, mas com alternativas de software."
    },
    "HOOD": {
        "areas": ["Infraestrutura Financeira Digital"],
        "papel": "Participante",
        "nota": "Plataforma de corretagem e ativos digitais; sem exclusividade estrutural."
    },
    "LRCX": {
        "areas": ["Semicondutores Avançados", "Equipamento de Fabrico (WFE)"],
        "papel": "Crítica",
        "nota": "Essencial em gravação (etch) e deposição para arquiteturas 3D NAND e lógica avançada."
    },
    "TER": {
        "areas": ["Automação & Robótica Industrial", "Semicondutores Avançados"],
        "papel": "Relevante",
        "nota": "Relevante em testes automatizados de chips e robótica colaborativa."
    },
    "INTC": {
        "areas": ["Semicondutores Avançados", "Computação Empresarial"],
        "papel": "Participante",
        "nota": "Tentativa de recuperação em foundry e x86; hoje não é gargalo único."
    },
    "IBM": {
        "areas": ["Cloud & Infraestrutura Digital", "Computação Quântica", "IA Empresarial"],
        "papel": "Relevante",
        "nota": "Forte presença em mainframe/híbrido e investigação quântica, em ambiente competitivo."
    },
}

AMPLIAR = "--sp1500" in sys.argv or os.getenv("SP1500")=="1"
# Permite combinar índices via CLI: --indices sp500,ftse100,msci (ou SP1500 / env INDICES)
INDICES_DISPONIVEIS = ("sp500", "sp400", "sp600", "nasdaq100", "ftse100", "msci")
def _ler_indices():
    if "--indices" in sys.argv:
        pos = sys.argv.index("--indices")
        if pos + 1 < len(sys.argv):
            pedidos = [x.strip().lower() for x in sys.argv[pos + 1].split(",") if x.strip()]
            validos = [x for x in pedidos if x in INDICES_DISPONIVEIS]
            if validos:
                return validos
    env_ind = os.getenv("INDICES", "").strip()
    if env_ind:
        validos = [x.strip().lower() for x in env_ind.split(",") if x.strip().lower() in INDICES_DISPONIVEIS]
        if validos:
            return validos
    return (["sp500", "sp400"] if AMPLIAR else ["sp500"]) + ["sp600", "nasdaq100", "ftse100", "msci"]
INDICES_ATIVOS = _ler_indices()

def componentes(n):
    colunas=["Symbol","Security","GICS Sector"]
    if DEMO:
        return pd.DataFrame([(f"{'D' if n==500 else str(n)[0]}{i:03d}",f"Empresa fictícia {i}",list(ETF)[i%11]) for i in range(220 if n==500 else 55)],columns=colunas)
    req=urllib.request.Request(f"https://en.wikipedia.org/wiki/List_of_S%26P_{n}_companies",headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=30) as resp:
        tabelas=pd.read_html(io.StringIO(resp.read().decode()))
    t=next(x for x in tabelas if set(colunas)<=set(x.columns))[colunas].copy()
    t["Symbol"]=t.Symbol.str.strip().str.replace(".","-",regex=False)
    t["GICS Sector"]=t["GICS Sector"].str.strip()
    if len(t)<n*.9 or not t["GICS Sector"].isin(ETF).all():
        raise ValueError(f"Composição incompleta do S&P {n}")
    return t

def componentes_nasdaq100():
    import re
    cols=["Symbol","Security","GICS Sector"]
    if DEMO:
        return pd.DataFrame([("ANT",*ADICIONAIS["ANT"]),("D000","Duplicada","Energy")]+
            [(f"ND{i:03d}",f"Nasdaq fictícia {i}",list(ETF)[i%11]) for i in range(98)],columns=cols)
    setores={"Technology":"Information Technology","Telecommunications":"Communication Services",
             "Basic Materials":"Materials","Consumer Cyclical":"Consumer Discretionary",
             "Healthcare":"Health Care","Consumer Defensive":"Consumer Staples",
             "Consumer Goods":"Consumer Staples","Consumer Services":"Consumer Discretionary"}
    def ler(url):
        req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept":"*/*"})
        with urllib.request.urlopen(req,timeout=30) as r:return r.read().decode()
    def validar(linhas):
        dados=[]
        for t,n,k in linhas:
            t,n,k=[re.sub(r"\[[^]]*\]","",str(x)).strip() for x in (t,n,k)]
            t=t.upper().replace(".","-")
            if not re.fullmatch("[A-Z][A-Z0-9-]{0,9}",t) or t=="NAN" or n in ("","nan"):continue
            k=setores.get(k,k)
            if t=="ANT":n,k=ADICIONAIS[t]
            dados.append((t,n,k if k in ETF else "Outro"))
        df=pd.DataFrame(dados,columns=cols).drop_duplicates("Symbol")
        if not 100<=len(df)<=110:raise ValueError("Nasdaq-100 incompleto")
        return df
    try:
        for tabela in pd.read_html(io.StringIO(ler("https://en.wikipedia.org/wiki/Nasdaq-100"))):
            tabela.columns=[str(x).strip() for x in tabela.columns]
            if not {"Ticker","Company"}<=set(tabela.columns):continue
            for k in ("GICS Sector","ICB Industry","Sector","Industry"):
                if k in tabela:
                    return validar(tabela[["Ticker","Company",k]].itertuples(index=False,name=None))
    except Exception as exc:
        print("Nasdaq-100 · segunda fonte",type(exc).__name__,flush=True)
    rows=json.loads(ler("https://api.nasdaq.com/api/quote/list-type/nasdaq100"))["data"]["data"]["rows"]
    return validar((r["symbol"],r["companyName"],r.get("sector")) for r in rows)

def componentes_ftse100():
    colunas=["Symbol","Security","GICS Sector"]
    if DEMO:
        return pd.DataFrame([(f"FT{i:03d}.L",f"FTSE fictícia {i}",list(ETF)[i%11]) for i in range(40)],columns=colunas)
    try:
        req=urllib.request.Request("https://en.wikipedia.org/wiki/FTSE_100_Index",headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=30) as resp:
            tabelas=pd.read_html(io.StringIO(resp.read().decode()))
        import re
        def rotulos(col):
            partes=col if isinstance(col,tuple) else (col,)
            return [re.sub(r"\[.*?\]","",str(p)).strip().casefold() for p in reversed(partes)]
        for tabela in tabelas:
            if not 90<=len(tabela)<=110:continue
            def coluna(opcoes):
                return next((j for j,c in enumerate(tabela.columns)
                             if any(p in opcoes for p in rotulos(c))),None)
            ticker=coluna({"ticker","epic","ticker symbol","tidm"})
            empresa=coluna({"company","company name","constituent"})
            if ticker is None or empresa is None or ticker==empresa:continue
            setor=next((j for j,c in enumerate(tabela.columns)
                        if any("sector" in p for p in rotulos(c))),None)
            t=pd.DataFrame({"Ticker":tabela.iloc[:,ticker],"Security":tabela.iloc[:,empresa]})
            setor_col=None
            if setor is not None:
                setor_col="Sector"
                t[setor_col]=tabela.iloc[:,setor]
            t=t.dropna(subset=["Ticker","Security"]).copy()
            t["Security"]=t.Security.astype(str).str.strip()
            t["Symbol"]=t.Ticker.astype(str).str.split("[").str[0].str.strip().str.upper().str.rstrip(".").str.replace(".","-",regex=False)+".L"
            t=t.drop_duplicates("Symbol")
            if len(t)>=90:break
        else:raise ValueError("Tabela de componentes do FTSE 100 indisponível ou incompleta")
        mapa = {"Banks":"Financials","Financial Services":"Financials","Insurance":"Financials","Oil & Gas":"Energy","Energy":"Energy","Basic Resources":"Materials","Chemicals":"Materials","Mining":"Materials","Industrials":"Industrials","Construction":"Industrials","Aerospace":"Industrials","Consumer Discretionary":"Consumer Discretionary","Retail":"Consumer Discretionary","Travel":"Consumer Discretionary","Consumer Staples":"Consumer Staples","Food":"Consumer Staples","Personal":"Consumer Staples","Health Care":"Health Care","Pharmaceuticals":"Health Care","Technology":"Information Technology","Software":"Information Technology","Telecommunications":"Communication Services","Media":"Communication Services","Utilities":"Utilities","Real Estate":"Real Estate"}
        def map_setor(val):
            s = str(val)
            for k,v in mapa.items():
                if k.lower() in s.lower(): return v
            return "Industrials"
        t["GICS Sector"]=t[setor_col].map(map_setor) if setor_col else "Industrials"
        return t[colunas]
    except Exception as exc:
        print("Aviso: não foi possível carregar FTSE 100:", exc, flush=True)
        return pd.DataFrame(columns=colunas)

def componentes_msci():
    # Proxy representativo de empresas globais MSCI World (ex-EUA / globais de elevada liquidez)
    colunas=["Symbol","Security","GICS Sector"]
    amostra=[
        ("NOVO-B.CO","Novo Nordisk","Health Care"),("ASML.AS","ASML Holding NV","Information Technology"),
        ("LVMH.PA","LVMH Moet Hennessy","Consumer Discretionary"),("SAP.DE","SAP SE","Information Technology"),
        ("NESN.SW","Nestle SA","Consumer Staples"),("SHEL.L","Shell plc","Energy"),
        ("AZN.L","AstraZeneca plc","Health Care"),("TM","Toyota Motor Corp","Consumer Discretionary"),
        ("SONY","Sony Group Corp","Information Technology"),("MC.PA","LVMH (Paris)","Consumer Discretionary"),
        ("OR.PA","L'Oreal SA","Consumer Staples"),("SIE.DE","Siemens AG","Industrials"),
        ("TTE.PA","TotalEnergies SE","Energy"),("HSBA.L","HSBC Holdings plc","Financials"),
        ("NVS","Novartis AG","Health Care"),("ROG.SW","Roche Holding AG","Health Care"),
    ]
    if DEMO:
        return pd.DataFrame([(f"MS{i:03d}",f"MSCI fictícia {i}",list(ETF)[i%11]) for i in range(25)],columns=colunas)
    return pd.DataFrame(amostra, columns=colunas)

def empresas():
    return componentes(500)

def dimensao(x):
    if x is None or x<=0 or not np.isfinite(x): return None
    return "Mega Cap" if x>=200e9 else "Large Cap" if x>=10e9 else "Mid Cap" if x>=2e9 else "Small Cap"

def volume_sessao(d,t="",agora=None):
    if d is None or d.empty: return {}
    if not DEMO or agora is not None:
        from zoneinfo import ZoneInfo
        europa=t.endswith((".L",".AS",".PA",".DE",".MI",".MC",".SW",".CO"))
        zona=ZoneInfo("Europe/Paris" if europa else "America/New_York")
        local=(agora or dt.datetime.now(dt.timezone.utc)).astimezone(zona)
        # Margem para o fornecedor atualizar o fecho, incluindo a mudança de hora.
        corte=dt.time(18,0) if europa else dt.time(16,30)
        ultimo=local.date()-dt.timedelta(days=int(local.time()<corte))
        while len(d) and d.index[-1].date()>ultimo: d=d.iloc[:-1]
    if d.empty: return {}
    v=d.Volume.iloc[-11:].to_numpy(dtype=float)
    if not np.isfinite(v[-1]) or v[-1]<0: return {}
    r=dict(volume=round(float(v[-1])),dataVol=str(d.index[-1].date()))
    if len(v)==11 and np.isfinite(v).all() and (v>=0).all():
        base=float(v[:-1].mean())
        r['baseVol']=round(base,2)
        if base>0: r['varVol']=round(100*(float(v[-1])/base-1),4)
    return r

def medidas(d):
    if d is None or len(d)<20: return {}
    c=d.Close.to_numpy(dtype=float)
    h=d.High.to_numpy(dtype=float)
    l=d.Low.to_numpy(dtype=float)
    if c[-1]<=0: return {}
    tr=np.maximum.reduce([h[1:]-l[1:],abs(h[1:]-c[:-1]),abs(l[1:]-c[:-1])])
    atr=float(tr[:14].mean())
    for v in tr[14:]: atr=(13*atr+float(v))/14
    return dict(atrPct=round(100*atr/c[-1],4),vol20=round(float(d.Volume.tail(20).mean())),
                valor20=round(float((d.Close*d.Volume).tail(20).mean())))

# Dados locais separados da demonstração. Validar a sessão do histórico recuperado antes de gerar sinais.
import gzip, hashlib
RAIZ=pathlib.Path(__file__).resolve().parent
LOCAL=RAIZ/(".dashboard_demo" if DEMO else ".dashboard_local")
CACHE=set()
INCIDENTES=[]
DIVISAS={".L":"GBp",".AS":"EUR",".PA":"EUR",".DE":"EUR",".MC":"EUR",".MI":"EUR",".SW":"CHF",".CO":"DKK"}
def bolsa(t):
    return next((s for s in DIVISAS if t.endswith(s)),"US")
def atomico(dest,conteudo):
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as tmp:
        nome=pathlib.Path(tmp.name)
        try:
            tmp.write(conteudo)
            tmp.flush()
            os.fsync(tmp.fileno())
        except Exception:
            tmp.close()
            nome.unlink(missing_ok=True)
            raise
    try:
        if dest.exists(): os.chmod(nome,dest.stat().st_mode & 0o777)
        elif dest.suffix=='.html': os.chmod(nome,0o644)
        os.replace(nome,dest)
    finally: nome.unlink(missing_ok=True)

def salvar_painel(out,html,registos,sessao):
    if not html.startswith("<!doctype html>") or "<script>const D=" not in html or "<script>Object.assign(D," not in html:
        raise ValueError("Página incompleta")
    if out.is_file():
        anterior=out.read_bytes()
        if b"<script>Object.assign(D," in anterior and anterior.rstrip().endswith(b"</script>"):
            atomico(out.with_suffix(".anterior.html"),anterior)
    if sessao:
        chaves="t data decisao tecnica pontos prazo tendencia formacao preco moeda rrReal potencial media n votos fr3 adx dist52 problema".split()
        itens=[{k:a.get(k) for k in chaves} for a in registos]
        stamp=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        arquivo=LOCAL/"decisoes"/sessao/(stamp+".json.gz")
        atomico(arquivo,gzip.compress(json.dumps(dict(versao=26,sessao=sessao,gerado=stamp,indices=INDICES_ATIVOS,acoes=itens),default=float,allow_nan=False).encode()))
    atomico(out,html.encode())

def fechar(d,t):
    if d is None or d.empty:return None
    d=d.copy()
    d.index=pd.DatetimeIndex(d.index).tz_localize(None).normalize()
    d=d.sort_index()
    d=d[~d.index.duplicated(keep="last")]
    if not DEMO:
        from zoneinfo import ZoneInfo
        zona="Europe/Paris" if bolsa(t)!="US" else "America/New_York"
        agora=dt.datetime.now(ZoneInfo(zona))
        corte=dt.time(18,0) if bolsa(t)!="US" else dt.time(16,30)
        limite=agora.date()-dt.timedelta(days=int(agora.time()<corte))
        d=d.loc[:str(limite)]
    if d.empty:return None
    valid=(d.Low>0)&(d.Close>=d.Low*.99999)&(d.Close<=d.High*1.00001)&(d.Volume>=0)&np.isfinite(d[['Close','High','Low','Volume']]).all(axis=1)
    if not valid.iloc[-1]:return None
    return d.loc[valid]

def recuperar_precos(px,ticks):
    CACHE.clear()
    motivos75={}
    try:picos75=json.loads((LOCAL/"picos69.json").read_text()) if not DEMO else {}
    except (OSError,ValueError):picos75={}
    for t in dict.fromkeys(ticks):
        arq=LOCAL/"precos"/(hashlib.sha256(t.encode()).hexdigest()+".csv.gz")
        d=fechar(px.pop(t,None),t)
        anterior=None
        if not DEMO and arq.exists() and (d is None or t not in ATUALIZACAO15):
            try:
                anterior=fechar(pd.read_csv(arq,index_col=0,parse_dates=True),t)
            except Exception as exc: INCIDENTES.append(f"{t} · cache ilegível ({type(exc).__name__})")
        if anterior is not None and (d is None or d.index[-1]<anterior.index[-1] or (len(d)<MIN_SESSOES<=len(anterior) and d.index[-1]==anterior.index[-1])):
            px[t]=anterior
            CACHE.add(t)
            causa="sem resposta válida" if d is None else ("resposta anterior ao histórico" if d.index[-1]<anterior.index[-1] else "resposta demasiado curta")
            motivos75[causa]=motivos75.get(causa,0)+1
            PICOS69.pop(t,None)
            pico=picos75.get(t) if isinstance(picos75,dict) else None
            if isinstance(pico,list) and len(pico)==3 and pico[2]==str(anterior.index[-1].date()) and isinstance(pico[0],(int,float)) and pico[0]>=anterior.High.max():
                PICOS69[t]=pico[:2]
        elif d is not None:
            px[t]=d
            if not DEMO:
                try:
                    atomico(arq,gzip.compress(d.to_csv().encode(),compresslevel=2))
                    if t not in ATUALIZACAO15:
                        arq.with_suffix(".ref25" if t in PRIORIDADE else ".max20").unlink(missing_ok=True)
                        atomico(arq.with_suffix(".max20" if t in PRIORIDADE else ".ref25"),b"25")
                except OSError as exc: INCIDENTES.append(f"{t} · falha ao guardar cache ({exc})")
    if motivos75:print("Motivos de recuperação:",motivos75,flush=True)
    return px

def corte75(t,agora=None):
    from zoneinfo import ZoneInfo
    us=bolsa(t)=="US"
    zona=ZoneInfo("America/New_York" if us else "Europe/Paris")
    local=(agora or dt.datetime.now(dt.timezone.utc)).astimezone(zona)
    dia=local.date()-dt.timedelta(days=int(local.time()<(dt.time(16,30) if us else dt.time(18))))
    while dia.weekday()>=5:dia-=dt.timedelta(days=1)
    return pd.Timestamp(dia)

def referencias75(px,ticks,series):
    refs={}
    for t in dict.fromkeys([*ticks,"SPY",*ETF.values()]):
        if t not in px or px[t].empty or t in CACHE:continue
        b=bolsa(t)
        refs[b]=max(refs.get(b,pd.Timestamp.min),px[t].index[-1])
    # Usar a sessão do índice de ações, sem depender da recolha do ETF.
    if series and len(series)>1 and series[1] is not None and len(series[1]):
        dia=pd.Timestamp(series[1].index[-1]).normalize()
        if dia<=corte75("SPY"):refs["US"]=max(dia,refs.get("US",pd.Timestamp.min))
    if not DEMO:
        # Um lote desatualizado não deve excluir um fecho posterior já guardado.
        for t in CACHE:
            if t in px and not t.endswith("=X") and px[t].index[-1]==corte75(t):
                refs[bolsa(t)]=px[t].index[-1]
    return refs

def cobertura75(validas,total,spy):
    if DEMO:return
    if not total or validas<.85*total or spy is None:
        raise SystemExit(f"Publicação cancelada · {validas}/{total} sinais válidos · SPY "
                         f"{'disponível' if spy is not None else 'indisponível'}. "
                         "Mínimo de 85% e SPY válido. Mantém-se a publicação anterior.")

def validar_sessao(t,d,refs):
    if d is None or d.empty:return "Sem cotação válida"
    if t in CACHE:
        ref=refs.get(bolsa(t))
        if ref is None or d.index[-1]!=ref or d.index[-1]>corte75(t):
            return "Cache · fecho sem confirmação ou anterior à sessão de referência"
    if d.index[-1]<refs.get(bolsa(t),d.index[-1]):return "Cotação desatualizada face à bolsa"
    if not DEMO and (dt.datetime.now(dt.timezone.utc).date()-d.index[-1].date()).days>4:
        return "Cotação com mais de quatro dias · verificar calendário"
    if d.Volume.iloc[-1]<=0:return "Última sessão sem volume"
    if len(d)<MIN_SESSOES:return f"Histórico curto ({len(d)}/{MIN_SESSOES})"
    if d.Close.tail(15).nunique()<2:return "RSI indefinido · preço constante"
    if d.High.tail(11).max()<=d.Low.tail(11).min():return "Estocástico indefinido"
    return None

def adicionais14(d,spy):
    if d is None or len(d)<30:return {}
    c,h,l=d.Close,d.High,d.Low
    ret={}
    if len(c)>=252:
        topo=float(h.tail(252).max())
        fundo=float(l.tail(252).min())
        if np.isfinite(fundo) and fundo>0:ret["min52"]=fundo
        ret.update(max52=topo,dist52=round(100*(1-float(c.iloc[-1])/topo),4))
    def wilder(a):
        a=np.array(a,float)
        x=np.full(len(a),np.nan)
        if len(a)>=14:
            x[13]=a[:14].mean()
            for j in range(14,len(a)):x[j]=(13*x[j-1]+a[j])/14
        return x
    u=h.diff().to_numpy()[1:];v=-l.diff().to_numpy()[1:]
    plus=wilder(np.where((u>v)&(u>0),u,0))
    minus=wilder(np.where((v>u)&(v>0),v,0))
    # No DX, o mesmo ATR divide os dois termos e cancela-se.
    dx=np.divide(100*abs(plus-minus),plus+minus,out=np.zeros_like(plus),where=plus+minus>0)
    val=wilder(dx[13:])[-1]
    if np.isfinite(val) and plus[-1]+minus[-1]>0:ret["adx"]=round(float(val),3)
    if spy is not None and not spy.empty:
        ref=spy.Close.copy()
        ref.index=ref.index.tz_localize(None).normalize()
        c=c.copy();c.index=c.index.tz_localize(None).normalize()
        dias=c.index.intersection(ref.index).sort_values()
        if len(dias) and (c.index[-1]-dias[-1]).days<=4:
            ultimo=dias[-1]
            ret["refFR"]=str(ultimo.date())
            for m in (1,3,6):
                inicio=ultimo-pd.DateOffset(months=m)
                i=dias.searchsorted(inicio,side="right")-1
                if i>=0 and (inicio-dias[i]).days<=5:
                    base=dias[i]
                    ret["fr"+str(m)]=round(100*float(c[ultimo]/c[base]-ref[ultimo]/ref[base]),4)
    return ret


# Rentabilidades calculadas em datas de calendário. Só os resultados vão para o HTML.
JANELAS15=("d1","s1","m1","m3","m6","a1","ytd","a3","a5","a10")
def inicio15():
    return (pd.Timestamp.now().normalize()-pd.DateOffset(years=10,months=2)).date().isoformat()

def caminho15(t):
    return LOCAL/"precos"/(hashlib.sha256(t.encode()).hexdigest()+".csv.gz")

def anterior15(t,integral=False):
    arq=caminho15(t)
    marca=arq.with_suffix(".max20" if integral or t in PRIORIDADE else ".ref25")
    if not arq.exists() or not marca.exists():return None
    try:
        # Uma revisão completa mensal deteta correções fora da sobreposição.
        if time.time()-marca.stat().st_mtime>30*86400:return None
        d=fechar(pd.read_csv(arq,index_col=0,parse_dates=True),t)
        if d is not None and (pd.Timestamp.now().normalize()-d.index[-1]).days<=20:return d
    except Exception:pass
    return None

def unir15(old,novo):
    if old is None or novo is None or novo.empty:return None
    novo=novo.copy()
    novo.index=novo.index.tz_localize(None).normalize()
    iguais=old.index.intersection(novo.index)
    if len(iguais)<min(5,len(old)) or novo.index[-1]<old.index[-1]:return None
    if not old.loc[novo.index[0]:].index.equals(iguais):return None
    for k in ("Close","High","Low","Volume"):
        if not np.allclose(old.loc[iguais,k],novo.loc[iguais,k],rtol=1e-6,atol=1e-8):return None
    return pd.concat([old.loc[old.index<novo.index[0]],novo])

def tecnico15(d):
    if d is None or DEMO or d.empty:return d
    return d.loc[d.index[-1]-pd.DateOffset(years=2):]

def serie15(d,t):
    if d is None or d.empty:return None
    c=d.Close
    if DEMO and len(d)>=MIN_SESSOES and t not in ("D000","D001"):
        # A demonstração prolonga apenas o passado. Preserva os sinais técnicos.
        rand=np.random.default_rng(int(hashlib.sha256(t.encode()).hexdigest()[:8],16))
        datas=pd.bdate_range(end=c.index[0]-pd.Timedelta(days=1),periods=2400)
        v=c.iloc[0]*np.exp(-np.cumsum(rand.normal(.00025,.011,len(datas)))[::-1])
        c=pd.concat([pd.Series(v,index=datas),c])
    return c

def passado20(d,t,graf):
    # Só compactar as sessões anteriores à série técnica.
    import base64
    if d is None or not graf or not graf[0]: return None
    c=serie15(d,t)
    c=c[c.index<graf[0][0]]
    if c.empty:return None
    lo,hi=d.Low.rolling(9).min(),d.High.rolling(9).max()
    k=100*(d.Close-lo).rolling(3).sum()/(hi-lo).rolling(3).sum()
    x=np.empty(len(c),dtype=[('dia','<i4'),('preco','<f4'),('k','<f4'),('vol','<f4')])
    x['dia']=(c.index-pd.Timestamp('1970-01-01')).days
    x['preco']=c
    x['k']=k.replace([np.inf,-np.inf],np.nan).reindex(c.index)
    x['vol']=d.Volume.reindex(c.index)
    return base64.b64encode(x.tobytes()).decode('ascii')

def retornos15(c,spy,setor):
    if c is None or len(c)<2:return {}
    fim=c.index[-1]
    limites=[c.index[-2],fim-pd.Timedelta(days=7),*[fim-pd.DateOffset(months=m) for m in (1,3,6,12)],
             pd.Timestamp(fim.year-1,12,31),*[fim-pd.DateOffset(years=a) for a in (3,5,10)]]
    def retorno(s,base):
        if s is None or base not in s.index or fim not in s.index:return None
        p,q=s.at[base],s.at[fim]
        return round(float(100*(q/p-1)),6) if p>0 and q>0 and np.isfinite([p,q]).all() else None
    r={}
    for k,lim in zip(JANELAS15,limites):
        i=c.index.searchsorted(lim,side="right")-1
        if i<0:continue
        base=c.index[i]
        if (lim-base).days>6 or (k=="d1" and (fim-base).days>7):continue
        val=retorno(c,base)
        if val is None:continue
        anual=None
        if k in ("a1","a3","a5","a10"):
            anual=round(float(100*((c.iloc[-1]/c.iloc[i])**(1/int(k[1:]))-1)),6)
        r[k]=[val,retorno(spy,base),retorno(setor,base),anual,str(base.date())]
    return r

def externo15(empresa,t,integral=False):
    integral=integral or t in PRIORIDADE
    anterior=anterior15(t,integral)
    if anterior is not None:
        try:
            fatia=empresa.history(period="3mo",auto_adjust=True,timeout=12)
            unido=unir15(anterior,fechar(fatia[["Close","High","Low","Volume"]],t))
            if unido is not None:
                atomico(caminho15(t),gzip.compress(unido.to_csv().encode(),compresslevel=2))
                return unido
        except Exception:pass
    dados=empresa.history(**({"period":"max"} if integral else {"start":inicio15()}),interval="1d",auto_adjust=True,timeout=20)
    dados=fechar(dados[["Close","High","Low","Volume"]],t)
    if dados is None:raise ValueError("Sem histórico disponível")
    try:
        atomico(caminho15(t),gzip.compress(dados.to_csv().encode(),compresslevel=2))
        caminho15(t).with_suffix(".ref25" if integral else ".max20").unlink(missing_ok=True)
        atomico(caminho15(t).with_suffix(".max20" if integral else ".ref25"),b"25")
    except OSError:pass
    return dados


ATUALIZACAO15=set()
PICOS69={}
def pico69(d):
    if d is None or d.empty:return None
    data=d.High.idxmax()
    return [float(d.at[data,"High"]),str(data.date())]

def topo69(d,t):
    if d is None or d.empty:return None
    if DEMO:
        c=serie15(d,t)
        return [float(c.max())*1.01,str(c.idxmax().date())]
    if t in CACHE and not caminho15(t).with_suffix(".max20").exists():return PICOS69.get(t)
    return PICOS69.get(t) or (pico69(d) if t in PRIORIDADE else None)

def cotacoes(ticks):
    ATUALIZACAO15.clear()
    PICOS69.clear()
    arquivo69=LOCAL/"picos69.json"
    try:antigos69=json.loads(arquivo69.read_text())
    except (ValueError,OSError):antigos69={}
    inicio69=inicio15()
    if DEMO:
        r = np.random.default_rng(1); idx = pd.bdate_range(end="2026-12-28", periods=320); out = {}
        for t in ticks:
            c = 100*np.exp(np.cumsum(r.normal(r.normal(.0005,.001), .015, len(idx))))
            out[t] = pd.DataFrame({"Close":c,"High":c*1.01,"Low":c*.99,"Volume":r.integers(1e6,5e6,len(idx))}, index=idx)
            if t=="ANT":out[t]=out[t].tail(28)
        return out
    import yfinance as yf
    ticks = sorted(dict.fromkeys(ticks),key=lambda t:t not in PRIORIDADE)
    out = {}
    campos = ["Close", "High", "Low", "Volume"]

    def obter(lote,curto=False):
        if not curto:
            prioritarios=[t for t in lote if t in PRIORIDADE]
            if 0<len(prioritarios)<len(lote):
                obter(prioritarios)
                obter([t for t in lote if t not in PRIORIDADE])
                return
        try:
            dados = yf.download(lote, period="3mo" if curto else "max", auto_adjust=True, group_by="ticker",
                                threads=False, progress=False, timeout=30)
        except Exception as exc:
            print(f"Erro na recolha de {len(lote)} símbolo(s): {exc}", flush=True)
            return
        if dados is None or dados.empty:
            return
        for t in lote:
            if isinstance(dados.columns, pd.MultiIndex):
                if t not in dados.columns.get_level_values(0):
                    continue
                df = dados[t]
            elif len(lote) == 1:
                df = dados
            else:
                continue
            if not set(campos).issubset(df.columns):
                continue
            df = df[campos].replace([np.inf, -np.inf], np.nan).dropna().sort_index()
            df = df[~df.index.duplicated(keep="last")]
            if not df.empty:
                if curto:
                    df=unir15(guardados[t],fechar(df,t))
                    if df is None:continue
                    ATUALIZACAO15.add(t)
                completo69=fechar(df.copy(),t)
                if completo69 is None or completo69.empty:continue
                # Um histórico mais antigo não deve substituir o máximo nem a sessão guardados.
                registo=antigos69.get(t)
                if isinstance(registo,list) and len(registo)==3 and str(completo69.index[-1].date())<str(registo[2]) and caminho15(t).exists():
                    out[t]=completo69 if t in PRIORIDADE else completo69.loc[inicio69:]
                    continue
                pico=pico69(completo69)
                if curto:
                    anterior69=antigos69[t]
                    if anterior69[2]!=str(guardados[t].index[-1].date()):continue
                    if anterior69[0]>pico[0]:pico=anterior69[:2]
                PICOS69[t]=pico
                antigos69[t]=pico+[str(completo69.index[-1].date())]
                out[t] = completo69 if t in PRIORIDADE else completo69.loc[inicio69:]

    for i in range(0, len(ticks), 50):
        lote=ticks[i:i+50]
        guardados={t:d for t in lote if t in antigos69 and (d:=anterior15(t)) is not None}
        if guardados:obter(list(guardados),True)
        longos=[t for t in lote if t not in out]
        if longos:obter(longos)
    # O yfinance pode devolver colunas vazias sem lançar uma exceção.
    for tentativa in (2, 3):
        faltam = [t for t in ticks if t not in out]
        if not faltam:
            break
        print(f"Tentativa {tentativa}/3: {', '.join(faltam)}", flush=True)
        time.sleep(2 ** (tentativa - 1))
        for t in faltam:
            obter([t])
    try:atomico(arquivo69,json.dumps(antigos69,allow_nan=False).encode())
    except OSError:INCIDENTES.append("Cache dos máximos indisponível")
    return out

def pivots(s, k=5, maior=True):
    f = max if maior else min
    return [i for i in range(k, len(s)-k) if s[i] == f(s[i-k:i+k+1])]

def formacao(c, h, l):
    """Heurística sobre os últimos 120 dias. Devolve (nome, sinal, alvo)."""
    c, h, l = c[-120:], h[-120:], l[-120:]; p = c[-1]
    T, F = pivots(h), pivots(l, maior=False)
    return next(candidatos27(p,h,l,T,F,40),("Sem formação clara",0,None))

def candidatos27(p,h,l,T,F,largura):
    if len(T) >= 3:
        a,b,d = T[-3:]; neck = l[a:d+1].min()
        if h[b] > max(h[a],h[d])*1.02 and abs(h[a]/h[d]-1) < .04 and p < neck: yield "Ombro-cabeça-ombro", -1, neck-(h[b]-neck)
    if len(F) >= 3:
        a,b,d = F[-3:]; neck = h[a:d+1].max()
        if l[b] < min(l[a],l[d])*.98 and abs(l[a]/l[d]-1) < .04 and p > neck: yield "OCO invertido", 1, neck+(neck-l[b])
    if len(F) >= 2 and F[-1]-F[-2] >= 10 and abs(l[F[-1]]/l[F[-2]]-1) < .03:
        neck = h[F[-2]:F[-1]+1].max()
        if neck < p < neck*1.08: yield "Fundo duplo confirmado", 1, neck+(neck-l[F[-1]])
    if len(T) >= 2 and T[-1]-T[-2] >= 10 and abs(h[T[-1]]/h[T[-2]]-1) < .03:
        neck = l[T[-2]:T[-1]+1].min()
        if neck*.92 < p < neck: yield "Topo duplo confirmado", -1, neck-(h[T[-1]]-neck)
    topo, fundo = h[-largura-1:-1].max(), l[-largura-1:-1].min()
    if (topo-fundo)/p < .15:
        if p > topo: yield "Rutura de retângulo (alta)", 1, topo+(topo-fundo)
        if p < fundo: yield "Rutura de retângulo (baixa)", -1, fundo-(topo-fundo)
    if len(T) >= 2 and len(F) >= 2:
        st, sf = h[T[-1]]/h[T[-2]]-1, l[F[-1]]/l[F[-2]]-1
        if abs(st) < .015 and sf > .02: yield "Triângulo ascendente", 1, h[T[-1]]+(h[T[-1]]-l[F[-2]])
        if abs(sf) < .015 and st < -.02: yield "Triângulo descendente", -1, l[F[-1]]-(h[T[-2]]-l[F[-1]])
        if st < -.01 and sf > .01: yield "Triângulo simétrico", 0, None

def linhas_formacao(h,l,nome,extremos27=None,largura=40):
    if extremos27 is None:
        h,l=h[-120:],l[-120:]
        T,F=pivots(h),pivots(l,maior=False)
    else:T,F=extremos27
    fim=len(h)-1
    def linha(idx,arr):
        return [[int(i-fim),round(float(arr[i]),3)] for i in idx]
    def horizontal(inicio,x):
        return [[inicio-fim,round(float(x),3)],[0,round(float(x),3)]]
    if nome.startswith("Triângulo"):
        return [linha(T[-2:],h),linha(F[-2:],l)]
    if "retângulo" in nome:
        return [horizontal(fim-largura,max(h[-largura-1:-1])),horizontal(fim-largura,min(l[-largura-1:-1]))]
    if nome=="Sem formação clara": return []
    alta=nome.startswith(("Fundo","OCO"))
    indices=(F if alta else T)[-3 if nome.startswith(("Ombro","OCO")) else -2:]
    forca,base=(l,h) if alta else (h,l)
    meio=max if alta else min
    extremos=linha(indices,forca)
    curva=[extremos[0]]
    for j,(u,v) in enumerate(zip(indices,indices[1:])):
        k=u+int((np.argmax if alta else np.argmin)(base[u:v+1]))
        curva+=linha([k],base)+[extremos[j+1]]
    return [curva,horizontal(indices[0],meio(base[indices[0]:indices[-1]+1]))]

def horizonte(ind,tend,s):
    # Atribuição descritiva do horizonte, independente do consenso.
    positivos = sum(i[2]>0 for i in ind[:4])
    curto = positivos>=3 or (positivos==2 and ind[6][2]>0)
    medio = tend=="Alta" or s>0
    return "Ambos" if curto and medio else "Curto prazo" if curto else "Médio prazo" if medio else None

def padroes73(c,h,l,v):
    """Padrões recentes. O canal termina sempre antes da sessão de rutura."""
    n=len(c)
    if n<6:return []
    # Ajustar em conjunto todos os comprimentos, sem voltar a calcular por janela.
    duracoes=np.r_[6:26,28,32,36,40,45,50,55,60]
    dias=np.arange(0,11)
    tam=np.repeat(duracoes,len(dias))
    fim=n-1-np.tile(dias,len(duracoes))
    ok=fim>=tam-1
    tam,fim=tam[ok],fim[ok]
    ini=fim-tam+1
    x=np.arange(tam.max())[None,:]
    idx=np.minimum(ini[:,None]+x,n-1)
    usar=x<tam[:,None]
    # Duas zonas de contacto afastadas. O canal deve conter os preços intermédios.
    def fronteira(serie,sign):
        z=serie[idx]*sign
        a=np.where(x*3<tam[:,None],z,-np.inf).argmax(axis=1)
        b=np.where(usar & (x*3>=2*(tam[:,None]-1)),z,-np.inf).argmax(axis=1)
        slope=(serie[ini+b]-serie[ini+a])/(b-a)
        base=serie[ini+a]-slope*a
        erro=np.where(usar,z-sign*(base[:,None]+slope[:,None]*x),0).max(axis=1)
        return base,slope,erro
    sup,ds,es=fronteira(h,1)
    inf,di,ei=fronteira(l,-1)
    largura=sup-inf
    final=largura+(ds-di)*(tam-1)
    delta=ds*(tam-1)
    deltaI=di*(tam-1)
    valido=(largura>.018*c[ini])&(largura<.30*c[ini])&(es<=.13*largura)&(ei<=.13*largura)
    valido &= (np.minimum(abs(h[ini]-sup),abs(l[ini]-inf))<=.13*largura)
    # Exigir oscilações entre os dois lados do canal, em vez de uma deriva linear.
    meio=(sup+inf)[:,None]/2+(ds+di)[:,None]*x/2
    faixa=largura[:,None]+(ds-di)[:,None]*x
    dist=c[idx]-meio
    lado=np.where(usar & (abs(dist)>.12*faixa),np.sign(dist),0)
    ultimo=np.maximum.accumulate(np.where(lado!=0,x,0),axis=1)
    seq=np.take_along_axis(lado,ultimo,axis=1)
    alternancias=(seq[:,1:]*seq[:,:-1]<0).sum(axis=1)
    convergente=(final>.15*largura)&(final<=.8*largura)
    # Evitar confundir uma fronteira horizontal com uma cunha.
    piso=.10*largura
    # As cunhas mantêm as durações e os critérios da v73.
    cunha=valido & (alternancias>=3) & np.isin(tam,[8,9,10,11,12,13,14,15,16,18,20,22,25,28,32,36,40,45,50,55,60])
    cunha &= convergente&(((delta>piso)&(deltaI>piso))|((delta<-piso)&(deltaI<-piso)))
    # Uma pausa curta admite duas alternâncias e um canal quase horizontal.
    pausa=valido & (tam<=25) & (alternancias>=2) & ~cunha
    flamula=pausa & convergente & (delta<-.05*largura) & (deltaI>.05*largura)
    bandeira=pausa & ~flamula & (abs(final-largura)<=.28*largura)
    inclinacao=(delta+deltaI)/2
    saida=[]
    for j in np.flatnonzero(valido&(cunha|flamula|bandeira))[::-1]:
        a,b=int(ini[j]),int(fim[j])
        dur=b-a+1
        vols=v[a:b+1]
        if not np.isfinite(vols).all() or vols.min()<=0:continue
        if vols[-(dur//2):].mean()>=vols[:dur//2].mean():continue
        top,base=float(sup[j]),float(inf[j])
        u,d=float(ds[j]),float(di[j])
        linhas=[[[a-n+1,round(y,4)],[b-n+1,round(y+m*(b-a),4)]] for y,m in ((top,u),(base,d))]
        inicio=a
        altura=float(largura[j])
        if cunha[j]:
            sinal=1 if u<0 else -1
            nome="Cunha descendente" if sinal==1 else "Cunha ascendente"
        else:
            if a<3 or dur>25:continue
            # Mastro direcional, com movimento de pelo menos 6% e consolidação limitada.
            polo=None
            for lado in (1,-1):
                if bandeira[j] and lado*inclinacao[j]>.08*altura:continue
                # Permitir que a pausa comece no extremo ou na sessão seguinte.
                z=a if lado*(c[a]-c[a-1])>=0 else a-1
                if z<3:continue
                if lado*(c[z]-(top if lado>0 else base))<-.45*altura:continue
                k=max(0,z-15)
                t=z-3-int(np.argmin(lado*c[k:z-2][::-1]))
                mov=lado*(c[z]-c[t])
                if mov<max(.06*c[t],1.25*altura):continue
                if mov<.60*np.abs(np.diff(c[t:z+1])).sum():continue
                recuo=c[z]-l[a:b+1].min() if lado>0 else h[a:b+1].max()-c[z]
                if recuo>.60*mov or recuo<0:continue
                if not np.isfinite(v[t+1:z+1]).all() or v[t+1:z+1].mean()<vols.mean():continue
                polo=(lado,t,float(mov))
                break
            if polo is None:continue
            sinal,inicio,altura=polo
            nome=("Flâmula" if flamula[j] else "Bandeira")+(" de alta" if sinal>0 else " de baixa")
            linhas.append([[inicio-n+1,float(c[inicio])],[z-n+1,float(c[z])]])
        alvo=None
        estado="Em formação"
        if b<n-1:
            r=b+1
            teto,chao=top+dur*u,base+dur*d
            if teto<=chao:continue
            nivel=teto if sinal>0 else chao
            if sinal*(c[r]-nivel)<=0:continue
            if not cunha[j] and sinal*(c[r]-c[b])<=0:continue
            pos=len(saida)
            saida.append((inicio,b,nome,None))
            # Reentrada no canal ou alvo já tocado, inclusive intradiariamente.
            bruto=nivel+sinal*altura
            if bruto<=0 or np.any(sinal*(c[r:]-nivel)<=0):continue
            if (h[r:].max()>=round(bruto,2) if sinal>0 else l[r:].min()<=round(bruto,2)):continue
            if not np.isfinite(v[r]) or v[r]<1.2*vols.mean():
                estado="Rutura sem confirmação de volume"
            else:
                alvo=round(bruto,2)
                if alvo<=0 or sinal*(alvo-round(float(c[-1]),2))<=0:continue
                estado="Rutura confirmada"
            linhas[0][-1]=[r-n+1,round(teto,4)]
            linhas[1][-1]=[r-n+1,round(chao,4)]
        info={}
        if not cunha[j]:
            info["pausa74"]=dur
            info["mov74"]=round(100*sinal*altura/c[inicio],2)
            if b<n-1:
                info["nivel74"]=round(float(nivel),3)
                if np.isfinite(v[r]):info["volume74"]=round(float(v[r]/vols.mean()),2)
        item=(inicio,b,nome,dict(nome=nome,s=sinal,alvo=alvo,linhas=linhas,estado73=estado,**info))
        if b<n-1:saida[pos]=item
        else:saida.append(item)
    return saida


def janelas27(c,h,l,v=None):
    recentes=[] if v is None else padroes73(c.values,h.values,l.values,v.values)
    p=float(c.iloc[-1])
    fim=c.index[-1]
    itens=[]
    for meses,k in ((1,2),(3,4),(6,5)):
        inicio=fim-pd.DateOffset(months=meses)
        i=c.index.searchsorted(inicio)
        if (c.index[0]-inicio).days>7 or len(c)-i<2*k+3:
            itens.append(dict(m=meses,nome="Histórico insuficiente",alvo=None,linhas=[]))
            continue
        H,L=h.values[i:],l.values[i:]
        T,F=pivots(H,k),pivots(L,k,False)
        largura=min(40,len(H)-1)
        encontrou=False
        for nome,sinal,valor in candidatos27(p,H,L,T,F,largura):
            encontrou=True
            ativo=valor is not None and np.isfinite(valor) and valor>0 and (valor-p)*sinal>0
            alvo=round(float(valor),2) if ativo else None
            if alvo is not None and (alvo<=0 or (alvo-round(p,2))*sinal<=0):alvo=None
            itens.append(dict(m=meses,nome=nome,alvo=alvo,s=sinal,
                        linhas=linhas_formacao(H,L,nome,(T,F),largura)))
        # Uma projeção por tipo em cada janela. Preferir o maior alvo ativo.
        novos={}
        # Fixar a consolidação mais longa para cada rutura antes de avaliar o volume.
        vistos=set()
        for inicio,fim73,nome73,form in recentes:
            if inicio<i or (fim73,nome73) in vistos:continue
            vistos.add((fim73,nome73))
            if form is None:continue
            atual=novos.get(form["nome"])
            if atual is None or (form["alvo"] or 0)>(atual["alvo"] or 0):
                novos[form["nome"]]=form
        itens.extend(dict(f,m=meses) for f in novos.values())
        if not encontrou and not novos:itens.append(dict(m=meses,nome="Sem formação clara",alvo=None,linhas=[]))
    # Desempate a favor da janela mais longa.
    return sorted(itens,key=lambda x:(x["alvo"] or 0,x["nome"]!="Histórico insuficiente" if len(c)<MIN_SESSOES else True,x["m"]),reverse=True)


def parcial76(a,d):
    """Descrever apenas os indicadores observáveis, sem pontuação agregada."""
    c,h,l,v=d.Close,d.High,d.Low,d.Volume
    p=float(c.iloc[-1])
    n=len(c)
    graf=dados_graf25(d)
    ind=[]
    def add(nome,x,sinal):
        if np.isfinite(x):ind.append((nome,f"{x:.2f}",int(sinal)))
    if n>=11:
        mom=p-c.iloc[-11]
        add("Momento 10",mom,np.sign(mom))
    if n>=13 and all(x is not None for x in graf[2][-3:]):
        k=graf[2][-1]; media=np.mean(graf[2][-3:])
        ind.append(("Estocástico K / %D",f"{k:.1f} / {media:.1f}",0 if k>80 else (1 if k>media else -1)))
    if n>=15:
        delta=c.diff().tail(14)
        if delta.abs().sum()>0:
            r=100*delta.clip(lower=0).sum()/delta.abs().sum()
            add("RSI 14",r,-1 if r>70 or r<45 else (1 if r>50 else 0))
            a["rsiAtual"]=float(r)
    if n>=20:
        ema=c.ewm(span=20,adjust=False).mean().iloc[-1]
        add("Média exponencial 20",ema,np.sign(p-ema))
        a["emaAtual"]=round(float(ema),2)
    if n>=21:
        obv=(np.sign(c.diff())*v).tail(20).sum()
        add("Variação OBV (20 dias)",obv,np.sign(obv))
    if n>=30:
        osc=100*(c.tail(10).mean()/c.tail(30).mean()-1)
        add("PPO 10−30 (%)",osc,np.sign(osc))
    if n>=34:
        m=c.ewm(alpha=.15,adjust=False).mean()-c.ewm(alpha=.075,adjust=False).mean()
        sig=m.ewm(alpha=.2,adjust=False).mean().iloc[-1]
        ind.append(("MACD vs sinal",f"{m.iloc[-1]:.2f} / {sig:.2f}",int(np.sign(m.iloc[-1]-sig))))
    for j in (50,200):
        if n>=j:
            media=float(c.tail(j).mean())
            a["m"+str(j)]=round(media,2)
            add(f"Média simples {j}",media,np.sign(p-media))
    js=janelas27(c,h,l,v)
    f=next((x for x in js if x["nome"]!="Histórico insuficiente"),js[0])
    alvo=f["alvo"]
    a.update(parcial76=True,serie=False,decisao="Sem dados",problema=f"{n}/{MIN_SESSOES} sessões · sem sinal global",
             data=str(c.index[-1].date()),preco=round(p,4),graf=graf,ind=ind,janelas27=js,
             formacao=f["nome"],linhas=f["linhas"],alvo=alvo,origem=f["nome"]+f" · {f['m']}M" if alvo else "Sem alvo técnico",
             potencial=round(100*(alvo/p-1),2) if alvo and p>0 else None,
             ytd=a["ret15"].get("ytd",[None])[0])

def analisar(df):
    c, h, l, v = df.Close, df.High, df.Low, df.Volume
    p = c.iloc[-1]; m50 = c.rolling(50).mean().iloc[-1]; m200 = c.rolling(200).mean().iloc[-1]
    e20 = c.ewm(span=20, adjust=False).mean().iloc[-1]
    s10, s30 = c.rolling(10).mean(), c.rolling(30).mean(); osc = (100*(s10-s30)/s30).iloc[-1]
    macd = c.ewm(alpha=.15, adjust=False).mean()-c.ewm(alpha=.075, adjust=False).mean()
    sinal = macd.ewm(alpha=.2, adjust=False).mean()
    mom = p-c.iloc[-11]; d = c.diff()
    rsi = 100-100/(1+d.clip(lower=0).rolling(14).mean()/(-d.clip(upper=0)).rolling(14).mean())
    lo, hi = l.rolling(9).min(), h.rolling(9).max()
    K = 100*(c-lo).rolling(3).sum()/(hi-lo).rolling(3).sum(); D = K.rolling(3).mean()
    obv = (np.sign(d).fillna(0)*v).cumsum()
    r, k = rsi.iloc[-1], K.iloc[-1]
    ind = [("Média exponencial 20", f"{e20:.2f}", 1 if p>e20 else -1),
      ("PPO 10−30 (%)", f"{osc:.2f}%", 1 if osc>0 else -1),
      ("MACD vs sinal", f"{macd.iloc[-1]:.2f} / {sinal.iloc[-1]:.2f}", 1 if macd.iloc[-1]>sinal.iloc[-1] else -1),
      ("Momento 10", f"{mom:.2f}", 1 if mom>0 else -1),
      ("RSI 14", f"{r:.0f}", -1 if r>70 or r<45 else (1 if r>50 else 0)),
      ("Estocástico K / %D", f"{k:.0f} / {D.iloc[-1]:.0f}", 0 if k>80 else (1 if k>D.iloc[-1] else -1)),
      ("OBV (20 dias)", "a subir" if obv.iloc[-1]>obv.iloc[-21] else "a descer", 1 if obv.iloc[-1]>obv.iloc[-21] else -1)]
    tend = "Alta" if p>m50>m200 else "Baixa" if p<m50<m200 else "Lateral"
    nome, s, _ = formacao(c.values, h.values, l.values)
    if len(df)>=MIN_SESSOES and (not np.isfinite([r,k,D.iloc[-1],osc,p,m50,m200]).all() or v.iloc[-1]<=0):
        return dict(serie=False,decisao="Sem dados",tecnica="Sem dados",pontos=None,formacao="Indicadores indefinidos ou sem volume",data=str(c.index[-1].date()),preco=float(p))
    pontos = sum(x[2] for x in ind) + {"Alta":2,"Lateral":0,"Baixa":-2}[tend] + 2*s
    dec = "Compra forte" if pontos>=7 else "Compra" if pontos>=3 else "Manter" if pontos>=-2 else "Venda"
    janelas=janelas27(c,h,l,v)
    principal=janelas[0]
    if principal["alvo"] is not None:
        alvo=principal["alvo"]
        origem=principal["nome"]+" · "+str(principal["m"])+"M"
    else:
        alvo,origem=None,"Sem alvo ativo nas três janelas"
    stop = l.iloc[-20:].min()*.99
    rr = (alvo-p)/(p-stop) if alvo and alvo>p>stop else None
    ano = c[c.index.year < c.index[-1].year]
    f = lambda x: None if x is None or pd.isna(x) else round(float(x),2)
    # Reutilizar o calendário de cada bolsa e calcular as médias só ao abrir o gráfico.
    graf = [c.index.strftime("%Y-%m-%d").tolist(), c.round(7).tolist(),
            [None if pd.isna(x) else round(float(x),4) for x in K],
            v.astype("int64").tolist()]
    return dict(prazo=horizonte(ind,tend,s) if pontos>=3 else None, graf=graf, janelas27=janelas, linhas=principal["linhas"], preco=f(p), tendencia=tend, formacao=nome, alvo=f(alvo), origem=origem, stop=f(stop), rr=f(rr), rrReal=float(rr) if rr is not None else None,
        pontos=int(pontos), pontosFormacao=int(2*s), emaAtual=f(e20), rsiAtual=None if pd.isna(r) else float(r), tecnica=dec, ind=ind, ytd=f((p/ano.iloc[-1]-1)*100) if len(ano) else None,
        m50=f(m50), m200=f(m200), serie=True, data=str(c.index[-1].date()))

def resumo_financeiro(i, setor):
    """Leitura descritiva, sem alterar o sinal técnico."""
    def val(k):
        x = i.get(k)
        return float(x) if isinstance(x,(int,float)) and np.isfinite(x) else None
    receita, lucro = val("totalRevenue"), val("netIncomeToCommon")
    vendas, resultados = val("revenueGrowth"), val("earningsQuarterlyGrowth")
    caixa, divida, liquidez = val("operatingCashflow"), val("debtToEquity"), val("currentRatio")
    especial = setor in ("Financials","Real Estate")
    margem = lucro/receita if receita and receita>0 and lucro is not None else None
    riscos = []
    if lucro is not None and lucro < 0: riscos.append("Prejuízo nos últimos 12 meses.")
    if vendas is not None and vendas < 0: riscos.append("Queda homóloga das receitas trimestrais.")
    if resultados is not None and resultados < 0: riscos.append("Variação homóloga negativa dos resultados trimestrais.")
    if not especial:
        if caixa is not None and caixa < 0: riscos.append("A atividade operacional consumiu caixa nos últimos 12 meses.")
        if divida is not None and (divida>200 or divida<0): riscos.append("Confirmar o endividamento e o valor dos capitais próprios no balanço.")
        if liquidez is not None and liquidez<1: riscos.append("O ativo corrente é inferior ao passivo corrente. Verificar a capacidade de pagamento a curto prazo.")
    if lucro is not None and lucro<0: estado = "Prejuízo"
    elif lucro is None or receita is None or receita<=0: estado = "Dados insuficientes"
    elif lucro == 0: estado = "Resultado nulo"
    elif riscos: estado = "Lucro com alertas"
    elif vendas is None or resultados is None or (not especial and caixa is None): estado = "Lucro · dados parciais"
    elif vendas>0 and resultados>0 and (especial or caixa>0): estado = "Lucro e crescimento"
    else: estado = "Com lucro"
    data = val("mostRecentQuarter")
    trimestre = dt.datetime.fromtimestamp(data,dt.timezone.utc).strftime("%d/%m/%Y") if data and 0<data<4102444800 else None
    perfil = ' '.join(str(i.get("longBusinessSummary") or '').split())
    return dict(estado=estado, receita=receita, lucro=lucro, margem=margem, vendas=vendas,
                resultados=resultados, caixa=caixa, divida=divida, liquidez=liquidez, especial=especial,
                riscos=riscos, moeda=i.get("financialCurrency"), trimestre=trimestre,
                atividade=i.get("industry"), perfil=perfil[:950]+("…" if len(perfil)>950 else ""))

CATEGORIAS = ("strongBuy","buy","hold","sell","strongSell")

def contar_opinioes(df, periodo="0m"):
    # Um período de cada vez. Nunca inferir contagens a partir da média.
    if df is None or df.empty or not {"period",*CATEGORIAS}.issubset(df.columns):
        return None
    atual=df.loc[df["period"]==periodo,list(CATEGORIAS)]
    if len(atual)!=1:
        return None
    valores=pd.to_numeric(atual.iloc[0],errors="coerce")
    if valores.isna().any() or any(not np.isfinite(x) or x<0 or x!=int(x) for x in valores):
        return None
    votos=[int(x) for x in valores]
    return votos if sum(votos)>0 else None

NEGOCIOS = {
 "NVDA":"Desenha processadores gráficos e sistemas de computação para inteligência artificial, centros de dados e videojogos.",
 "TSM":"Fabrica semicondutores por encomenda para empresas que desenham os seus próprios chips.",
 "SNDK":"Vende memória flash e soluções de armazenamento, incluindo discos SSD e cartões de memória.",
 "AMAT":"Fornece equipamentos, materiais e serviços para o fabrico de semicondutores e ecrãs.",
 "GOOGL":"A Alphabet reúne a Google, o YouTube e o Google Cloud. Gera receitas com publicidade, serviços na nuvem e subscrições.",
 "AMZN":"Opera lojas online, presta serviços de logística e publicidade e fornece computação na nuvem através da AWS.",
 "SKHY":"Fabrica memórias DRAM, HBM e NAND usadas em servidores, dispositivos móveis e sistemas de inteligência artificial.",
 "META":"Opera o Facebook, o Instagram e o WhatsApp. A publicidade nas suas plataformas é uma fonte central de receitas.",
 "ASML.AS":"Fabrica máquinas de litografia que transferem padrões microscópicos para as pastilhas usadas na produção de chips.",
 "AVGO":"A Broadcom desenvolve semicondutores para redes e comunicações e fornece software de infraestrutura empresarial.",
 "PANW":"Fornece serviços e software de cibersegurança para redes empresariais, aplicações e ambientes na nuvem.",
 "TGT":"A Target vende bens de consumo, vestuário, alimentação e artigos para o lar em lojas e online nos Estados Unidos.",
 "MU":"A Micron produz memórias e soluções de armazenamento para centros de dados, computadores e outros dispositivos.",
 "VRT":"Fornece sistemas de energia, refrigeração e gestão de infraestruturas para centros de dados.",
 "MRVL":"Desenha chips para redes de dados, armazenamento e infraestrutura de computação na nuvem.",
 "IREN":"Opera centros de dados para computação de inteligência artificial e mineração de Bitcoin.",
 "GLW":"A Corning produz vidro especializado, cerâmica e fibra ótica para comunicações, eletrónica e indústria.",
 "LITE":"Produz componentes óticos e lasers para redes de comunicações, centros de dados e aplicações industriais.",
 "VST":"A Vistra produz e comercializa eletricidade nos Estados Unidos.",
 "IONQ":"Desenvolve computadores quânticos de iões aprisionados e sistemas de redes quânticas.",
 "QBTS":"A D-Wave desenvolve sistemas quânticos e serviços de computação para resolver problemas de otimização.",
 "RGTI":"A Rigetti desenvolve processadores quânticos supercondutores e disponibiliza acesso a sistemas quânticos na nuvem.",
 "PLTR":"Desenvolve plataformas que integram e analisam dados para empresas e organismos públicos.",
 "HOOD":"A Robinhood oferece uma plataforma de investimento e negociação de ações, opções e criptoativos.",
 "LRCX":"A Lam Research fornece equipamentos de deposição, gravação e limpeza para o fabrico de chips.",
 "TER":"A Teradyne vende sistemas de teste automático de semicondutores e soluções de robótica industrial.",
 "INTC":"Desenha e fabrica processadores e outros semicondutores para computadores e centros de dados.",
 "IBM":"Fornece software, consultoria e infraestrutura tecnológica empresarial, incluindo nuvem híbrida e inteligência artificial."
}

def selecionar_noticias(itens, agora):
    from urllib.parse import urlsplit
    candidatos=[]
    for item in itens or []:
        try:
            c=item.get("content") or item
            titulo=" ".join(c.get("title","").split())
            link=(c.get("canonicalUrl") or {}).get("url") or (c.get("clickThroughUrl") or {}).get("url") or c.get("link","")
            u=urlsplit(link)
            if not titulo or u.scheme!="https" or not u.hostname: continue
            fonte=(c.get("provider") or {}).get("displayName") or c.get("publisher") or u.hostname
            data=c.get("pubDate") or c.get("displayTime") or c.get("providerPublishTime")
            if not data: continue
            momento=pd.to_datetime(data,unit="s" if isinstance(data,(int,float)) else None,utc=True)
            if not agora-dt.timedelta(days=7)<=momento<=agora: continue
            candidatos.append((momento,titulo,fonte,link))
        except (TypeError,ValueError,AttributeError,OverflowError):
            continue
    saida=[]; vistos=set()
    for momento,titulo,fonte,link in sorted(candidatos,key=lambda x:x[0],reverse=True):
        chave=link.split("?")[0]
        if chave in vistos or titulo.casefold() in vistos: continue
        vistos.update((chave,titulo.casefold()))
        saida.append(dict(titulo=titulo,fonte=fonte,url=link,data=momento.strftime("%d/%m/%Y %H:%M UTC")))
        if len(saida)==3: break
    return saida

def recolher_noticias(ordem, parar, limite=None):
    import yfinance as yf
    erros=0
    for a in ordem:
        if parar.is_set() or (limite is not None and limite.is_set()): break
        k="news:"+a["t"]
        salvo=ler25(k,1 if a["t"] in PRIORIDADE else 3)
        if salvo is not None:
            a["noticias"]=salvo
            continue
        try:
            itens=yf.Ticker(a["t"]).get_news(count=8,tab="news")
            a["noticias"]=selecionar_noticias(itens,dt.datetime.now(dt.timezone.utc))
            gravar25(k,a["noticias"])
            erros=0
        except Exception as exc:
            erros+=1
            if "RateLimit" in type(exc).__name__ or "429" in str(exc) or erros>=6:
                parar.set()
            print("Notícias indisponíveis:",a["t"],type(exc).__name__,flush=True)

def enriquecer(acoes):
    # Manter os downloads de cotações sequenciais. Apenas perfis em paralelo.
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    ordem = sorted(acoes, key=lambda a:(not a["lista"], -a.get("pontos",-99)))
    for a in ordem:
        a["negocio"]=NEGOCIOS.get(a["t"])
        t_info = TEMAS_2027.get(a["t"])
        if t_info:
            a["temas2027"] = t_info
        else:
            setor_map = {
                "Information Technology": (["IA & Software", "Semicondutores / Cloud"], "Participante", "Exposição setorial tecnológica; confirmar papel específico em 2027."),
                "Health Care": (["Biotecnologia & Saúde Digital"], "Participante", "Exposição setorial de saúde; confirmar pipeline clínico."),
                "Energy": (["Transição & Fiabilidade Elétrica"], "Participante", "Exposição energética; confirmar ativos críticos."),
                "Utilities": (["Energia & Refrigeração para Data Centers", "Transição & Fiabilidade Elétrica"], "Participante", "Infraestrutura regulada de rede/geração."),
                "Industrials": (["Automação & Robótica Industrial", "Infraestrutura"], "Participante", "Exposição industrial cíclica."),
                "Financials": (["Infraestrutura Financeira Digital"], "Participante", "Serviços financeiros."),
            }
            areas, papel, nota = setor_map.get(a.get("setor",""), (["Desenvolvimento Setorial 2027"], "Participante", "Classificação genérica por setor."))
            a["temas2027"] = {"areas": areas, "papel": papel, "nota": nota}
    limitar = Event()
    if DEMO:
        return perfis(ordem, limitar)
    caps_us=nasdaq_capitalizacoes()
    for a in ordem:
        if a["moeda"]=="USD" and a["t"] in caps_us:
            a["capNasdaq"]=caps_us[a["t"]]
    with ThreadPoolExecutor(max_workers=5) as pool:
        parar_noticias=Event()
        noticias=[a for a in ordem if a["t"] in PRIORIDADE or a.get("tecnica") in ("Compra forte","Venda")]
        noticias.sort(key=lambda a:a["t"] not in PRIORIDADE)
        canais=[pool.submit(recolher_noticias,noticias[i::2],parar_noticias,limitar) for i in range(2)]
        resultados=list(pool.map(lambda lote: perfis(lote, limitar),
                                 [ordem[i::3] for i in range(3)]))
        for canal in canais: canal.result()
    return any(resultados)

def nasdaq_capitalizacoes():
    url="https://api.nasdaq.com/api/screener/stocks?tableonly=false&limit=25&download=true"
    try:
        pedido=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"Dashboard-SP500/1.0"})
        with urllib.request.urlopen(pedido,timeout=12) as resp:
            data=json.load(resp)["data"]
        rows=data.get("rows") or (data.get("table") or {}).get("rows") or []
        saida={}
        for row in rows:
            t=str(row.get("symbol") or "").strip().upper().replace(".","-").replace("/","-")
            valor=positivo(str(row.get("marketCap") or "").replace("$","").replace(",",""))
            if t and valor: saida[t]=valor
        print("Nasdaq · capitalizações recebidas:",len(saida))
        return saida
    except Exception as exc:
        print("Nasdaq indisponível:",type(exc).__name__,str(exc)[:140])
        return {}

def positivo(x):
    if isinstance(x,dict): x=x.get("raw")
    try: x=float(x)
    except (ValueError,TypeError,OverflowError): return None
    return x if np.isfinite(x) and x>0 else None

def obter_capital(i, empresa, moeda):
    if not isinstance(i,dict): i={}
    moeda=str(i.get("currency") or moeda).strip()
    valor=positivo(i.get("marketCap"))
    if valor:
        # Para cotações em pence, só aceitar uma escala confirmada.
        if moeda in ("GBX","GBp"):
            n=positivo(i.get("sharesOutstanding"))
            p=positivo(i.get("currentPrice")) or positivo(i.get("regularMarketPrice"))
            if not n or not p:return None,moeda,"Escala GBP/GBp não confirmada"
            razao=valor/(n*p)
            if .0075<=razao<=.0125:return valor*100,moeda,"Perfil em GBP · reconciliação com GBp"
            if not .75<=razao<=1.25:return None,moeda,"Escala GBP/GBp incoerente"
        return valor,moeda,"Perfil"
    n=positivo(i.get("sharesOutstanding"))
    preco=positivo(i.get("currentPrice")) or positivo(i.get("regularMarketPrice"))
    if n and preco: return positivo(n*preco),moeda,"Estimativa por ações em circulação e cotação"
    if empresa is not None and moeda not in ("GBX","GBp"):
        try:
            dados=empresa.fast_info
            valor=positivo(dados["market_cap"])
            if valor:
                try: moeda=dados["currency"] or moeda
                except Exception: pass
                return valor,moeda,"Cotação rápida"
        except Exception: pass
    return None,moeda,"Sem capitalização disponível"

def calcular_piotroski(b, r, c):
    """Demonstrações anuais. Valores em falta ficam fora do denominador."""
    datas = sorted(set().union(*(set(x.columns) for x in (b,r,c))), reverse=True)
    if not datas:
        return {}
    d = datas[0]
    def anterior(x):
        return next((y for y in datas if x is not None and 350 <= (x-y).days <= 380),None)
    p = anterior(d)
    q = anterior(p)
    def ler(tab,data,*campos):
        for k in campos:
            if data in tab.columns and k in tab.index:
                v = pd.to_numeric(tab.at[k,data],errors='coerce')
                if pd.notna(v) and np.isfinite(v):
                    return float(v)
    def dividir(x,y):
        return x/y if x is not None and y is not None and y>0 else None
    def ratios(x,y):
        fim,inicio = (ler(b,z,'Total Assets') for z in (x,y))
        media = (fim+inicio)/2 if fim and inicio and min(fim,inicio)>0 else None
        vendas = ler(r,x,'Total Revenue')
        lucro = ler(r,x,'Net Income Before Extraordinary Items','Net Income Continuous Operations','Net Income')
        return (dividir(lucro,inicio),dividir(ler(c,x,'Operating Cash Flow'),inicio),
                dividir(ler(b,x,'Long Term Debt'),media),
                dividir(ler(b,x,'Current Assets'),ler(b,x,'Current Liabilities')),
                dividir(ler(r,x,'Gross Profit'),vendas),dividir(vendas,inicio))
    roa,fluxo,divida,liq,margem,rot = ratios(d,p)
    ant,_,da,la,ma,ra = ratios(p,q)
    emissao = ler(c,d,'Common Stock Issuance')
    if emissao is None and ler(c,d,'Issuance Of Capital Stock')==0:
        emissao = 0
    testes = [(roa,0),(fluxo,0),(roa,ant),(fluxo,roa),(divida,da),
              (liq,la),(emissao,0),(margem,ma),(rot,ra)]
    sinais = [None if x is None or y is None else x<y if j==4 else x==0 if j==6 else x>y
              for j,(x,y) in enumerate(testes)]
    n = sum(s is not None for s in sinais)
    total = sinais.count(True)
    return dict(fscore=round(9*total/n,1) if n else None,
                piotro=dict(data=str(d)[:10],n=n,total=total,sinais=sinais,valores=testes))

def qualidade18(empresa,i):
    try:
        if DEMO:
            if not i: return {}
            j = int(i['operatingCashflow']/1e9+.5)
            d,p,q = pd.to_datetime(['2025-12-31','2024-12-31','2023-12-31'])
            b = pd.DataFrame({d:[16,7-j,3+i['currentRatio'],(3+i['currentRatio'])/i['currentRatio']],
                              p:[15,6,4,3],q:[14,None,None,None]},
                             index=['Total Assets','Long Term Debt','Current Assets','Current Liabilities'])
            r = pd.DataFrame({d:[12,3+j,i['netIncomeToCommon']/1e9],p:[12/(1+i['revenueGrowth']),4,1.3]},
                             index=['Total Revenue','Gross Profit','Net Income'])
            c = pd.DataFrame({d:[i['operatingCashflow']/1e9,None if j==2 else int(j==0)]},
                             index=['Operating Cash Flow','Common Stock Issuance'])
            return calcular_piotroski(b,r,c)
        if empresa is not None:
            def anual(nome):
                try:
                    tab = getattr(empresa,nome)
                    if isinstance(tab,pd.DataFrame):
                        return tab.dropna(axis=1,how='all')
                except Exception as exc:
                    print('Dados anuais indisponíveis:',nome,type(exc).__name__)
                return pd.DataFrame()
            return calcular_piotroski(anual('balance_sheet'),anual('income_stmt'),anual('cashflow'))
    except Exception as exc:
        print('Piotroski indisponível:',getattr(empresa,'ticker',''),type(exc).__name__)
    return {}

def alvos_mensais(acoes,hoje):
    mes=hoje.strftime("%Y-%m")
    anterior=(hoje.replace(day=1)-dt.timedelta(days=1)).strftime("%Y-%m")
    if DEMO:
        for a in acoes:
            if a.get("alvoA") and a.get("anterior"):
                a["alvoAnterior"]=round(a["alvoA"]*(.94+.03*(sum(map(ord,a["t"]))%5)),2)
        return
    chave="consenso:"+mes
    antigos=ler25("consenso:"+anterior,75) or {}
    atuais=ler25(chave,45) or {}
    for a in acoes:
        k=a["t"]+"|"+str(a.get("moeda"))
        if k in antigos:
            a["alvoAnterior"],a["dataAnterior"]=antigos[k]
        if a.get("alvoA"):
            atuais[k]=[a["alvoA"],hoje.isoformat()]
    if atuais:gravar25(chave,atuais)

def perfis(acoes, limitar):
    import math
    if not DEMO:
        import yfinance as yf
    falhas_votos = 0
    for a in acoes:
        t = a["t"]
        i = {}
        empresa = None
        a["votos"] = a["anterior"] = None
        if DEMO:
            j = sum(map(ord,t))%5
            if j != 4:
                a["anterior"] = [[12,7,2,0,0],[7,10,2,0,0],[5,15,0,0,0],[1,10,5,2,1]][j]
                a["votos"] = [[14,6,0,0,0],[9,8,3,0,0],[4,11,4,1,0],[0,12,7,0,1]][j]
                i = dict(totalRevenue=12e9,netIncomeToCommon=[-1,1,2,3][j]*1e9,
                    operatingCashflow=(j-0.5)*1e9,financialCurrency=a["moeda"],
                    revenueGrowth=[-.1,-.03,.07,.2][j],earningsQuarterlyGrowth=[None,-.1,.04,.23][j],
                    debtToEquity=[240,110,65,40][j],currentRatio=[.6,1.1,1.5,2][j],
                    mostRecentQuarter=1790726400, industry="Exemplo fictício",
                    longBusinessSummary="Exemplo de demonstração. Os valores e a atividade apresentados são fictícios.",
                    recommendationMean=1.3+j*.4,numberOfAnalystOpinions=20,
                    targetMeanPrice=(a.get("preco") or 0)*1.15)
        else:
            # A cache pode estar vazia, mesmo que a consulta seguinte falhe.
            perfil=ler25("perfil:"+t,1)
            i=perfil if isinstance(perfil,dict) else {}
            votos=ler25("votos:"+t,1)
            if not limitar.is_set():
                try:
                    empresa=yf.Ticker(t)
                    if not i:
                        perfil=empresa.info
                        if isinstance(perfil,dict) and perfil:
                            i=perfil
                            gravar25("perfil:"+t,i)
                except Exception as exc:
                    print("Perfil indisponível:",t,type(exc).__name__,flush=True)
                    empresa=None
                    if "RateLimit" in type(exc).__name__ or "429" in str(exc):
                        limitar.set()
            if not votos and empresa is not None and not limitar.is_set() and falhas_votos<3:
                try:
                    recs=empresa.get_recommendations()
                    votos=[contar_opinioes(recs),contar_opinioes(recs,"-1m")]
                    if votos[0]:gravar25("votos:"+t,votos)
                    falhas_votos=0
                except Exception as exc:
                    falhas_votos+=1
                    if "RateLimit" in type(exc).__name__ or "429" in str(exc):
                        limitar.set()
                    print("Distribuição indisponível:",t,type(exc).__name__,flush=True)
            if isinstance(votos,list) and len(votos)==2:
                a["votos"],a["anterior"]=votos
        capital,a["capMoeda"],a["fonteCap"]=obter_capital(i,empresa if i and not a.get("capNasdaq") and not limitar.is_set() else None,a["moeda"])
        if DEMO:
            k=sum(map(ord,t))
            a["fonteCap"]="Demonstração"
            capital=[350e9,55e9,5e9,900e6,None][k%5]
        alternativo=a.pop("capNasdaq",None)
        if alternativo and a["capMoeda"]=="USD" and (not capital or a["fonteCap"].startswith("Estimativa")):
            capital=alternativo
            a["fonteCap"]="Nasdaq · Stock Screener"
        a["capLocal"]=capital if isinstance(capital,(int,float)) and math.isfinite(capital) and capital>0 else None
        k="fund:"+t
        trimestre=i.get("mostRecentQuarter")
        salvo=None if DEMO else ler25(k,7)
        if salvo and (not trimestre or trimestre==salvo["trim"]):
            a.update(salvo["campos"])
        else:
            campos=dict(fin=resumo_financeiro(i,a["setor"]))
            campos.update(qualidade18(empresa if not limitar.is_set() else None,i))
            if not DEMO and i and campos.get("piotro",{}).get("n"):
                gravar25(k,dict(trim=trimestre,campos=campos))
            a.update(campos)
        for chave, campo in (("media","recommendationMean"),("n","numberOfAnalystOpinions"),("alvoA","targetMeanPrice")):
            x = i.get(campo)
            if isinstance(x,(float,int)) and math.isfinite(x) and x>0: a[chave]=x
    return limitar.is_set() or falhas_votos>=3

HTML = """<!doctype html><html lang=pt><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Análise de ações · Mercados globais</title>
<style>body{font:14px system-ui;margin:0;padding:16px;background:#f4f7f8;color:#112c43}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}
.c{background:#fff;border-radius:8px;padding:12px;cursor:pointer;border:2px solid transparent}.c:hover{border-color:#00746c}table{width:100%;border-collapse:collapse;background:#fff}
td,th{padding:6px;border-bottom:1px solid #dde5e8;text-align:left}tbody tr{cursor:pointer}.w{overflow-x:auto}.p{color:#00746c}.n{color:#b44130}input{padding:8px;margin:10px 0}button,.c{cursor:pointer;font:inherit}button{background:#124257;color:white;border:0;padding:10px;border-radius:6px;margin:4px}
table{font-size:11.5px;table-layout:auto}th{background:#13354a;color:white;font-size:10.5px;line-height:1.15;white-space:normal}tr.grupos th{background:#0b2333;font-size:9.5px;text-transform:uppercase;letter-spacing:.4px;color:#9fefda;border-bottom:1px solid #2b5570;text-align:center;padding:3px 2px}td,th{padding:4px 3px;vertical-align:middle}small{font-size:10px;line-height:1.15}tr.venda,tr.venda *{background:#fff0ef;color:#af1823}
tbody tr:hover{outline:2px solid #317e80;outline-offset:-2px}.fav{color:#995700}small{display:block;font-size:12px}td:nth-child(2){min-width:145px}
summary{cursor:pointer;color:#075663}#det{scroll-margin:14px}#pesquisaAcoes77{width:210px}h1{margin:0}#tab{max-height:none;overflow:visible}thead{position:sticky;top:0;z-index:2}

:is(#watch,#minhas79){background:#113c58;color:white;text-align:left;margin:0}:is(#watch,#minhas79):hover{background:#125e68}
#tab input{height:19px;width:19px;cursor:pointer;accent-color:#00746c}
#tab .saude{margin:0;background:#edf3f6;color:#173953;font-weight:650;padding:4px 5px;text-align:left;min-width:0;font-size:10.5px;line-height:1.15}
#tab .saude.bom{background:#e0f6eb;color:#006550}#tab .saude.risco,#tab .venda .saude{background:#ffeded;color:#a82c28}
#tab .venda .saude *{color:inherit;background:inherit}#tab .saude small{font-weight:400}
#tab .saude:hover{text-decoration:underline}#tab td:nth-child(2){min-width:0}#tab td:nth-child(3){min-width:85px}
#det:not(:empty),dialog{background:white;padding:20px;border-radius:14px;margin:20px auto;max-width:1080px;color:#16354c}
dialog{margin:auto;border:0;width:min(86vw,720px);max-height:84vh;line-height:1.55}dialog::backdrop{background:#071e35aa}
dialog form{position:sticky;top:0;float:right}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px}
dl div,.nota,#leitura{background:#f0f6f8;padding:12px;border-radius:6px}dd{font-weight:bold;font-size:17px;margin:0}
#leitura{font-variant-numeric:tabular-nums}select{font:inherit;padding:6px}svg text{font-size:13px}
button[aria-pressed=true]{background:#007867}#tab tbody tr:hover{background:#f0f6fb}#det tbody tr{cursor:auto}
.prazo{display:block;width:fit-content;background:#dceef9;color:#164568;font-weight:650;white-space:nowrap;padding:3px 6px;border-radius:4px;margin-top:4px}
#legendaVotos{display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px;margin:0 0 10px;font-size:13px}
#legendaVotos span{display:inline-flex;gap:6px;align-items:center}
#legendaVotos i{width:11px;height:11px;border-radius:3px;box-shadow:inset 0 0 0 1px #0001}
.apoio{display:block;font-size:11.5px;margin-bottom:1px}.analiseVotos{display:flex;align-items:center;gap:4px;width:auto;max-width:118px;text-align:left;font-size:10px;font-variant-numeric:tabular-nums}.analiseVotos svg{width:46px;height:44px}
.analiseVotos svg{display:block;flex:none}
.analiseVotos svg text{font:10px system-ui,sans-serif;font-weight:inherit}
.analiseVotos svg text[font-weight="700"]{font-weight:700}
#tab .venda .analiseVotos svg *{background:transparent}
.analiseVotos,#precoGraf svg{cursor:pointer}
.analiseVotos:hover,.analiseVotos:focus-visible,#precoGraf svg:focus-visible{outline:2px solid #00857d;border-radius:9px}
#corpo a{color:#00645e}#corpo small{color:#466076}
.guia{margin:5px 0 12px;font-size:13px;line-height:1.8}
#tab .mudanca{font-weight:700;white-space:nowrap;font-size:14px}
#tab .mudanca.subiu,.guia .subiu{color:#007044}
#tab .mudanca.desceu,.guia .desceu{color:#be1827}
#tab .mudanca.igual{color:#526478}
.filtros{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:12px 0}
#caps button,#limpar{background:#fff;border:1px solid #c9d9de;color:#244459;margin:2px;padding:8px}
#caps button[aria-pressed=true]::before{content:"✓ ";font-weight:bold}
#caps button[aria-pressed=true]{color:white;background:#006c64}
.cap{display:inline-block;white-space:nowrap;border-radius:4px;padding:3px 6px;font-weight:bold}
.cat1{color:#623892;background:#f2eaff}.cat2{color:#184e86;background:#e3efff}.cat3{color:#854305;background:#fff1dc}.cat4{color:#98253b;background:#ffe7ed}
#tab .campoFin{cursor:pointer}#tab .campoFin .saude{width:100%}
.controlo,#prioridades,#ativos{display:flex;align-items:center;flex-wrap:wrap;gap:5px}
.controlo{margin-top:5px}
#tab .ordenar{background:transparent;font-weight:600;padding:3px 0;margin:0;text-align:left}
#tab .ordenar b{white-space:nowrap;color:#9fefda}
#tab .ordenar:hover{text-decoration:underline}
#prioridades button,#ativos button,#resetOrdem{margin:2px;padding:6px 9px;background:#deeeef;color:#124257}
#ativos button{background:#ffedca;color:#634006}
#valoresFiltro input{max-width:116px}
.instrucoes{margin:6px 0 12px}
#exportar{background:#00745d;font-weight:650}#exportar:disabled{opacity:.5;cursor:default}.motivo{margin:12px 0;padding:14px 18px;border-left:4px solid #a27716;background:#fff9ec;line-height:1.45;border-radius:6px}
.motivo.favoravel{background:#eef8f4;border-color:#00705e}
.motivo.desfavoravel{background:#fff3f2;border-color:#bf3737}
.motivo h3{margin:0;font-size:19px}.motivo p{margin:7px 0}
.temas2027{margin:10px 0 14px;padding:12px 16px;border-radius:8px;background:#f2f7fa;border:1px solid #c9dce6}
.temas2027 b{color:#113c58}.chips2027{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}
.chip2027{background:#dceef9;color:#123d5d;font-weight:600;font-size:12px;padding:3px 8px;border-radius:999px}
.papel2027{display:inline-block;padding:2px 8px;border-radius:5px;font-weight:700;font-size:12px}
.papel-unica{background:#e5dcff;color:#4a1d96}.papel-critica{background:#d9f5ec;color:#065f46}.papel-relevante{background:#fef3c7;color:#92400e}.papel-participante{background:#e5e7eb;color:#374151}
.conta{display:flex;gap:8px 20px;flex-wrap:wrap;margin:10px 0;padding:8px;background:#ffffffca}
.filtros{padding:8px 10px;border:1px solid #d2e1e7;border-radius:8px;background:white}

#tab{overflow:visible;max-height:none;margin:10px 0;border-radius:10px;border:1px solid #cddce3}
#tab table{font-size:15px;border-collapse:separate;border-spacing:0;font-variant-numeric:tabular-nums}
#tab td,#tab th{padding:10px 8px;line-height:1.3}
#tab th,#tab button.ordenar,#tab .saude,#tab .apoio{font-size:14px}
#tab small{font-size:13px;line-height:1.3;margin-top:3px}
#tab th:nth-child(n+4):nth-child(-n+9){background:#075c60}
#tab tr:not(.venda) td:nth-child(n+4):nth-child(-n+9){background:#eef9f7}
#tab td:nth-child(5){font-size:20px;font-weight:750;text-align:center}
#tab td:nth-child(3),#tab th:nth-child(3){position:sticky;left:0;min-width:146px;max-width:185px}
#tab td:nth-child(3){background:white;border-left:5px solid var(--cor);z-index:1;box-shadow:1px 0 #d8e3e8}
#tab .venda td:nth-child(3){background:#fff0ef}
#tab td:nth-child(3) b{font-size:17px}
#tab .empresa{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:180px}
#tab td:nth-child(4){min-width:102px}
#tab td:nth-child(8){min-width:112px}
#tab td:nth-child(9){min-width:104px}
#tab td:nth-child(13){white-space:nowrap}
#tab tbody tr:hover td{box-shadow:inset 0 0 0 999px #1277890c}
#tab .campoCap{cursor:pointer;text-decoration:underline dotted;text-underline-offset:4px}
#tab .venda .cap{color:#af1823;background:#ffdfdf}
#tab .notaPt{font-size:13px;font-weight:600}
#chaveDec{line-height:1.6;margin:12px 0;padding:10px 14px;border-left:5px solid #075c60;background:#e5f4f1}
#dados{line-height:1.65;margin:10px 0}
#dados summary{font-weight:650}
@media(max-width:600px){body{padding:6px}#tab td:nth-child(3),#tab th:nth-child(3){min-width:102px;max-width:115px}#tab .empresa{max-width:108px}}

#tab th:nth-child(2) strong{display:block;font-weight:800;color:#b6fff0}
@media(min-width:900px){
 body{padding-inline:clamp(5px,.65vw,14px)}
 #tab table{width:100%;table-layout:fixed;font-size:clamp(11px,.91vw,15px)}
 #tab table tr>:is(td,th):nth-child(n){box-sizing:border-box;min-width:0;max-width:none;white-space:normal;overflow-wrap:anywhere;hyphens:auto;padding:7px clamp(2px,.21vw,5px);line-height:1.23}
 #tab thead{position:sticky;top:0;z-index:4}
 #tab table tr>:nth-child(3){position:static}
 #tab td:nth-child(3){border-left-width:clamp(3px,.27vw,5px)}
 #tab .empresa{max-width:100%;white-space:normal;overflow:visible}
 #tab td:nth-child(3) b{font-size:1.12em}
 #tab td:nth-child(5){font-size:1.2em}
 #tab th,#tab button.ordenar,#tab .saude,#tab .apoio,#tab .mudanca{font-size:clamp(10px,.83vw,14px)}
 #tab small,#tab .notaPt,#tab .analiseVotos{font-size:clamp(10px,.75vw,13px);line-height:1.2}
 #tab .ordenar,#tab .prazo,#tab .cap,#tab .mudanca,#tab .saude,#tab .analiseVotos div{box-sizing:border-box;min-width:0;max-width:100%;padding-inline:1px;white-space:normal;overflow-wrap:anywhere;hyphens:auto}
 #tab .ordenar{width:100%;text-align:center}
 #tab th,#tab td{text-align:center}
 #tab td:nth-child(3),#tab td:nth-child(8),#tab td:nth-child(16){text-align:left}
 #tab .prazo{margin-inline:auto}
 #tab input{margin:0;max-width:100%;width:clamp(13px,1vw,19px)}
 #tab .analiseVotos{max-width:100%;justify-content:center;text-align:center}
 #tab .analiseVotos svg{width:42%;height:auto}
 #tab .empresa,#tab .cap,#tab td:nth-child(3) b{hyphens:none}
}
@media(min-width:900px) and (max-width:1540px){
 #tab .analiseVotos{flex-direction:column;gap:1px}
 #tab .analiseVotos svg{width:min(48px,100%)}
 #tab .analiseVotos .apoio{display:inline;margin-right:3px}
}
@media(max-width:899px){#tab{overflow-x:auto;max-height:none}}
#tab td:nth-child(20) .mudanca{font-size:clamp(10px,.77vw,14px);white-space:normal;background:transparent}

.topo,.buscaTopo{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.topo{justify-content:space-between}
.topo h1{font-size:clamp(19px,1.85vw,30px);line-height:1.2}
.buscaTopo{position:relative;max-width:100%}
.buscaTopo button,.buscaTopo #pesquisaAcoes77{margin:0;box-sizing:border-box;border-radius:7px;padding:8px 11px;font:inherit}
.buscaTopo #pesquisaAcoes77{width:clamp(200px,18vw,315px);border:1px solid #b4c5d1;flex:1;min-width:155px}
#ajudaTopo,#fecharBusca{background:#dfedf0;color:#104454;font-weight:600}
#guiaTopo{width:min(700px,85vw);max-height:75vh;overflow:auto;line-height:1.55}
#guiaTopo small,#guiaTopo summary{font-size:15px;line-height:1.5}
#guiaTopo summary{margin-top:15px;font-weight:650}
#guiaTopo code{overflow-wrap:anywhere}
#painelYahoo{position:absolute;right:0;top:calc(100% + 6px);background:white;border:1px solid #cedce2;border-radius:9px;box-shadow:0 6px 24px #152d4726;padding:12px;z-index:15;width:min(510px,90vw);box-sizing:border-box;max-height:55vh;overflow:auto;line-height:1.5}
#fecharBusca{float:right;margin-left:8px}
#resultadosYahoo button{margin:2px;text-align:left}
#painelYahoo:has(#resultadosYahoo:empty),#memoria:empty{display:none}
@media(max-width:850px){.buscaTopo{width:100%}#painelYahoo{width:100%}}
#sino{position:relative;display:inline-flex;align-items:center;padding:7px;background:#e0edf1;color:#113c58}
#novoAlerta{position:absolute;top:2px;right:3px;width:8px;height:8px;background:#cf2838;border:2px solid white;border-radius:50%}
#avisosWatch{width:min(90vw,560px);max-height:75vh;overflow:auto;color:#143548}
#avisosWatch h2{font-size:19px}
#listaAvisos summary{padding:14px 0;border-top:1px solid #dce6e9;font-weight:650}
#listaAvisos p{margin:0 0 16px;line-height:1.5}
:is(#watch,#minhas79){padding:12px;line-height:1.42;border:2px solid #113c58;border-radius:8px}
:is(#watch,#minhas79) .p{color:#83efd0}:is(#watch,#minhas79) .n{color:#ffb5ac}:is(#watch,#minhas79) small{color:#daebf5;margin-top:3px}
:is(#watch,#minhas79)[aria-pressed=true]{border-color:#10a18c}
#qDados,.aux14{background:#fff;border:1px solid #cbdbdf;color:#143548;border-radius:12px;padding:12px 15px;margin:10px 0}
#qDados summary{font-weight:650}#qConteudo{max-height:45vh;overflow:auto;font-size:14px;overflow-wrap:anywhere}
.grid14{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:12px;margin:10px 0}
.grid14 strong{font-size:17px}.aux14 button{margin-top:10px}
#tab .parAlvos{text-align:center;line-height:1.25;font-variant-numeric:tabular-nums}
#tab .parAlvos small{color:#445969;margin:0 0 2px;font-weight:500}
#tab .parAlvos div+div{border-top:1px solid #cbdade;margin-top:4px;padding-top:4px}
#tab .f18{background:#fff;border:1px solid #90b5b4;color:#104d50;font-weight:bold;padding:3px;cursor:pointer}#tab .f18 small{font-size:10px}#tab .p14{background:#e3f1f5;border:0;padding:3px 5px;color:#124961;font:inherit;max-width:100%;text-decoration:underline;cursor:pointer}
#hist14{box-sizing:border-box;width:min(96vw,860px);border:none;color:#18384b;border-radius:15px;padding:20px;max-height:85vh;overflow:auto}
#hist14 table{width:100%;min-width:600px;table-layout:auto;font-size:14px}#hist14 td,#hist14 th{text-align:center;min-width:0;padding:9px 6px;white-space:normal}
#hist14::backdrop{background:#031c2f77}
#tab #periodo15{display:block;font:inherit;box-sizing:border-box;width:100%;min-width:0;max-width:100%;border-radius:4px;background:#fff;color:#14364c;padding:3px 0;margin-top:4px}
#tab .abrir15,#rent15 .prazo15{font:inherit;cursor:pointer;background:transparent;color:#144767;max-width:100%;padding:3px 0;border:0;text-decoration:underline;text-underline-offset:3px}
#rent15{width:min(96vw,1070px);max-height:88vh;box-sizing:border-box;border:0;border-radius:16px;padding:clamp(12px,2vw,26px);overflow:auto;color:#15384c}
#rent15::backdrop{background:#091d32a8}
#rent15 .comparar15{display:grid;grid-template-columns:minmax(0,1fr) 236px;gap:15px}
#rent15 .box15{overflow:auto}
#rent15 table{width:100%;min-width:660px;table-layout:auto;font-size:13px;border-collapse:collapse}
#rent15 th,#rent15 td{min-width:0;padding:8px 6px;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
#rent15 tr{cursor:default;outline:0}
#rent15 tr>:first-child{text-align:left;position:sticky;left:0}
#rent15 td:first-child{background:white}
#rent15 .ativa15 td{background:#dcf3ec}
#rent15 .perfil15{background:#f1f7fa;padding:17px;border-radius:12px}
#rent15 .par15{display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap}
#rent15 .eixo15{height:16px;position:relative;margin:6px 0 18px;background:#dee7eb;border-radius:4px}
#rent15 .eixo15:after{content:"";position:absolute;left:50%;height:100%;border-left:1px solid #718995}
#rent15 i{position:absolute;height:100%;border-radius:3px}
@media(max-width:945px){#rent15 .comparar15{display:block}#rent15 .perfil15{margin-top:12px}#rent15 td,#rent15 th{padding:5px}}
#pontos17{width:min(94vw,510px);max-height:88vh;box-sizing:border-box;padding:20px;border:0;border-radius:16px;color:#15394c;overflow:auto;font-size:14px}
 #pontos17::backdrop{background:#0e263a88}#pontos17 h2{margin:0 0 5px;font-size:22px}#pontos17 h3{margin:14px 0 6px;font-size:14px}
 #pontos17 .saldo17{background:#eff5f8;padding:10px;border-radius:8px;margin:10px 0}
 .bons17{display:flex;gap:5px;flex-wrap:wrap}.bons17 span{padding:4px 8px;border-radius:6px;background:#dcf4ed;color:#005948;font-weight:600;font-size:13px}
 .linha17{display:grid;grid-template-columns:28% 1fr 25px;gap:6px;padding:7px 0;border-bottom:1px solid #dfeaed;font-size:13px;overflow-wrap:anywhere}.linha17 strong{text-align:right}
 #pontos17 small{margin-top:10px;line-height:1.4}
#painel26,#contas26,.navega26,.opcoes26{display:flex;align-items:center;flex-wrap:wrap;gap:7px}
#painel26{margin:15px 0 8px;justify-content:space-between}
#contas26 span,.sinal26{font-weight:650;border-radius:6px;display:inline-block;padding:5px 8px;background:#edf2f5;color:#415668}
#contas26 span{font-size:13px}#contas26 b{font-size:15px;margin-left:5px}
#painel26 .d0,#tab .d0{background:#006954;color:white}
#painel26 .d1,#tab .d1{background:#d6f3e7;color:#005a46}
#painel26 .d2,#tab .d2{background:#fff1cb;color:#724700}
#painel26 .d3,#tab .d3{background:#ffe2df;color:#982328}
.opcoes26 button,.navega26 button,#setores26{background:white;color:#153d52;border:1px solid #b6ccd3;padding:6px 10px;margin:0}
.opcoes26 button[aria-pressed=true]{background:#143e55;color:white}
.navega26{justify-content:center;margin:8px 0}.navega26:empty{display:none}.navega26 button:disabled{opacity:.45;cursor:default}
#sec[hidden]{display:none}
#sec>[aria-pressed=true]{outline:3px solid #087c70;outline-offset:2px;box-shadow:0 0 0 2px white}
#sec>[aria-pressed=true]>b:first-child:before{content:"✓ ";font-weight:900}
#sec>*:focus-visible{box-shadow:inset 0 0 0 3px #f6ad31}
#sec{gap:14px;margin:6px 5px 12px}#setores26{font-size:13px;margin-left:8px}
#tab.res26 tr>:is(:nth-child(7),:nth-child(16),:nth-child(17),:nth-child(18),:nth-child(19),:nth-child(20),:nth-child(21),:nth-child(22)){display:none}
#tab.res26 .analiseVotos svg{display:none}
#tab.res26 .analiseVotos .apoio{display:block;margin-bottom:3px}
#tab.res26 .analiseVotos div{font-size:11px}
#tab.res26 .analiseVotos .apoio{font-size:14px}
#tab.res26 .venda td{color:#15364a}
#tab.res26 .venda .cap{background:#e8eff4;color:#193e58}
#tab.res26 .venda .parAlvos .p{color:#00746c}
#tab.res26 .venda .parAlvos .n{color:#b44130}
#tab.res26 .venda .sinal26{background:#ffe2df;color:#982328}
#tab.res26 button.ordenar{hyphens:none}
#tab.res26 .empresa{max-width:100%;white-space:nowrap;text-overflow:ellipsis;overflow:hidden}
#tab.res26 .parAlvos div{display:flex;align-items:center;justify-content:space-between;gap:3px;flex-wrap:wrap}
#tab.res26 .parAlvos small{font-size:11px}
#tab.res26 td{font-size:clamp(12px,1vw,15px);background:white;color:#15364a}
#tab.res26 tbody tr:nth-child(even) td{background:#f6fafc}
#tab.res26 td:nth-child(3){border-left:4px solid var(--cor)}
#tab.res26 .sinal26{font-size:clamp(12px,.93vw,14px)}
#tab.res26 .analiseVotos{display:block}
#tab.res26 th,#tab.res26 button.ordenar{font-size:clamp(11px,.92vw,14px)}
#tab.res26 td:nth-child(13){white-space:normal}
#tab.res26 .cap{white-space:normal}
@media(max-width:1049px){
 body{padding:8px}.topo h1{font-size:20px}.topo,.buscaTopo,.controlo,.filtros,.filtros>div,.controlo details{max-width:100%;box-sizing:border-box;min-width:0}
 .buscaTopo{flex-wrap:wrap}.buscaTopo #pesquisaAcoes77{min-width:100px;flex:1;width:100px}
 .controlo select,.filtros select,select#indicador{max-width:100%}
 #tab.res26{overflow:visible}
 #tab.res26 table,#tab.res26 tbody{display:block;width:100%}
 #tab.res26 thead,#tab.res26 colgroup{display:none}
 #tab.res26 tbody{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,350px),1fr));gap:10px}
 #tab.res26 tbody tr{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));border:1px solid #d2dfe4;border-top:4px solid var(--cor);border-radius:10px;background:white;padding:5px}
 #tab.res26 table tbody tr td:nth-child(n){padding:6px 3px;min-width:0;max-width:none;position:static;background:white;font-size:13px;text-align:center;grid-column:span 2;box-sizing:border-box;overflow-wrap:anywhere;border-left:0;box-shadow:none}
 #tab.res26 table tbody tr td:nth-child(1){grid-column:span 1}
 #tab.res26 table tbody tr td:nth-child(2){display:none}
 #tab.res26 table tbody tr td:nth-child(3){grid-column:span 3;text-align:left}
 #tab.res26 table tbody tr td:nth-child(14),#tab.res26 table tbody tr td:nth-child(15){grid-column:span 3;order:1}
 #tab.res26 table tbody tr td:nth-child(8){grid-column:span 4} #tab.res26 table tbody tr td:nth-child(10){grid-column:span 2} #tab.res26 table tbody tr td:nth-child(5),#tab.res26 table tbody tr td:nth-child(6){grid-column:span 3}
 #tab.res26 td[data-label]::before{display:block;content:attr(data-label);font-size:11px;color:#436177;font-weight:600;margin-bottom:4px}
 #tab.res26 .parAlvos{padding:0 4px}
 #tab.res26 table tbody tr td:nth-child(13){grid-column:span 6} #tab.res26 td:nth-child(13)::before{display:inline;margin-right:8px}
 #painel26 .opcoes26{width:100%}#contas26{gap:4px}#contas26 span{font-size:12px;padding:4px 6px}
 #mobile26{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}
 #mobile26 select{max-width:100%}
}
@media(min-width:1050px){#mobile26{display:none}}
#mobile26[hidden]{display:none}
#tab .mais27{display:inline-flex;align-items:center;justify-content:center;color:white;background:#07655e;font-size:17px;border:0;border-radius:50%;width:24px;height:24px;cursor:pointer;margin:1px;padding:0}
#tab .alvo27{display:block;flex-basis:100%;font-size:11px;line-height:1.25;color:#174c60;text-align:left}
#tab.res26 .alvo27{display:block;margin-top:1px;color:#174c60;font-size:11px}
#comparar27{width:min(520px,88vw);padding:18px;border:0;border-radius:12px;color:#16384a;max-height:82vh}
#comparar27::backdrop{background:#0d29376b}
#opcoes27 h3{margin:14px 0 0;color:#006859;border-bottom:2px solid #b8dcd7}
#opcoes27 .item27{display:grid;grid-template-columns:1fr auto auto;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid #dfebec}
#opcoes27 small{color:#07655e;font-weight:700}
#formGraf27{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:#eef8f7;border-left:4px solid #007568;padding:10px;margin:8px 0}
#formGraf27 select{max-width:100%}#ver27{margin-left:auto}
#tab:not(.res26) table{min-width:1450px}
#tab:not(.res26){overflow:visible}
#tab:not(.res26) thead{position:sticky;top:var(--topo87,0px);z-index:5}
@media screen and (max-width:1500px){
 #tab:not(.res26){overflow-x:auto}
 #tab:not(.res26) thead{position:relative;top:auto;transform:translateY(var(--deslocamento87,0px))}
}
#tab .analiseVotos.mensal,.analiseVotos.mensal{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:3px;max-width:180px;margin:auto;text-align:center;color:#14394a;font-size:12px;line-height:1.3}
.mensal .mesA{background:#eef3f7;border-radius:5px;padding:3px 0}
.mensal .mesA+.mesA{background:#ddf4ef;color:#07594e}
.mensal .votosA{display:block;font-variant-numeric:tabular-nums}

.mensal .votosA{font-weight:750}
.mensal .grafA{display:flex;align-items:end;justify-content:center;height:32px;margin:3px auto}
.mensal .barraA{display:flex;flex-direction:column-reverse;width:22px;border-radius:3px;overflow:hidden}
.mensal .rodapeA{grid-column:1/-1;font-size:11px;font-weight:600}
#tab .mensal .mesA{hyphens:none}
#tab .parAlvos>div{min-height:24px}
#tab .parAlvos>div+div{font-size:.94em}
#tab .alvo27{text-align:center}
#tab.res26 .alvo27{text-align:left}
#tab .parAlvos>div:first-child{min-height:46px;align-content:center}
#tab.res26 .parAlvos>div:first-child{align-content:center}
#tab.res26 td:nth-child(15){border-left:1px solid #d5e1e6}
 </style>
<header class="topo"><h1>Análise de ações · Mercados globais</h1><div class="buscaTopo"><input id=pesquisaAcoes77 type=search autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" maxlength=100 placeholder="Nome da empresa ou ticker" aria-label="Pesquisar todas as ações"><button id="anoTop68" type="button">Ranking S&amp;P 500</button><button id=buscarYahoo title="Pesquisar no Yahoo Finance">Yahoo Finance</button><button id=sino type=button aria-haspopup=dialog aria-label="Notificações da Watch List"><svg aria-hidden=true width=21 height=21 viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M18 9a6 6 0 0 0-12 0c0 6-3 6-3 8h18c0-2-3-2-3-8M10 21h4M12 2v1"/></svg><span hidden id=novoAlerta></span></button><button id=ajudaTopo aria-haspopup="dialog">Ajuda</button>
<div id=painelYahoo><button id=fecharBusca aria-label="Fechar resultados">×</button><div id=resultadosYahoo role=status></div></div></div></header><section id=mercadoVix style="background:white;color:#143548;border:1px solid #dce6e9;border-radius:14px;padding:15px;margin:12px 0"></section><dialog id=avisosWatch aria-labelledby=tituloAvisos><form method=dialog><button style="float:right">Fechar ×</button></form><h2 id=tituloAvisos>Mercado e Watch List</h2><p>Abre um aviso para ler a justificação. Ao fechar o painel, só ficam os avisos por ler.</p><div id=listaAvisos></div></dialog>
<dialog id=guiaTopo aria-labelledby=tituloAjuda><form method=dialog><button style="float:right">Fechar ×</button></form><h2 id=tituloAjuda>Pesquisa e análise</h2>
<small>A pesquisa por nome ou ticker respeita os filtros ativos. Apaga o texto para voltar à seleção anterior.</small>
<details><summary>Como ativar a pesquisa externa</summary><p>Na página publicada, executa no computador <code>python dashboard_sp500.py --pesquisa</code> e mantém o terminal aberto. O serviço local requer pandas, numpy e yfinance. Se necessário, autoriza a ligação local no navegador.</p>
<p>Escreve o nome ou símbolo, escolhe «Pesquisar no Yahoo Finance» e seleciona a ação. Só a consulta externa envia o texto pesquisado ao fornecedor. Marca a caixa na tabela para guardar uma cópia no navegador. Repete a consulta para atualizar as cotações externas. Estas ações ficam fora do ranking diário dos índices.</p></details>

<details><summary>Como interpretar a ordem e o potencial de lucro</summary>
<p>A ordenação começa pela decisão (Compra forte, Compra, Manter e Venda), seguida pela qualidade ajustada ao risco: maior Ganho/Risco (G/R), maior Potencial em ATR, confluência de prazo (Ambos, Curto prazo e Médio prazo), apoio dos analistas (%) e, por fim, ordem alfabética do símbolo. Os valores indisponíveis ficam no fim do grupo em que o critério é aplicado. A posição compara todas as ações analisadas no mesmo setor.</p>
<p>A percentagem soma os votos de Compra e Compra forte e divide pelo total das cinco categorias. A ordenação usa a fração antes do arredondamento. Cada coluna mostra a soma das recomendações de Compra forte e Compra sobre o total. As barras mostram os cinco tipos de recomendação. Passa o cursor sobre cada barra para consultar o preço-alvo médio do mês, quando disponível. Um traço indica dados indisponíveis.</p>
<p>Sete indicadores, tendência (±2) e formação gráfica (±2). Compra a partir de 3 pontos. Compra forte a partir de 7 com média dos analistas até 2 e pelo menos 10 opiniões. Manter entre −2 e 2. Venda abaixo de −2.</p>
<p><b>Curto prazo (1 a 4 semanas)</b> exige pelo menos três sinais positivos entre EMA 20, PPO 10−30 (%), MACD e momento de 10 sessões, ou dois com OBV a subir. <b>Médio prazo (mais de 1 até 6 meses)</b> requer preço acima da SMA 50 e SMA 50 acima da SMA 200, ou uma formação de alta. <b>Ambos</b> significa que as duas regras se verificam. Estes horizontes são indicativos e não correspondem a prazos garantidos para atingir o alvo.</p>
<p>Capitalização em USD, em milhares de milhões. Small Cap abaixo de 2, Mid Cap de 2 a menos de 10, Large Cap de 10 a menos de 200 e Mega Cap a partir de 200. Quando o perfil não inclui a capitalização, o painel pode usar o Nasdaq Stock Screener para títulos em USD, uma estimativa pela cotação e ações em circulação ou uma consulta rápida. Clica na categoria para consultar a fonte. As cotações em euros usam o câmbio EUR/USD disponível. A categoria é independente da pertença ao índice. A posição por dimensão compara empresas do mesmo setor e categoria. As setas continuam a medir o setor completo.</p>
<p>ATR 14 (%) mede a amplitude diária pelo método de Wilder, em percentagem do preço. O potencial em ATR divide o potencial percentual pelo ATR percentual e indica a distância ao alvo em unidades de volatilidade. Um valor alto pode significar um alvo mais distante. O ganho/risco compara a distância ao alvo com a distância ao stop. Cada limite (&gt; 1, ≥ 1,5 ou ≥ 2) exige um alvo acima do preço e um stop inferior. O volume diário corresponde à última sessão considerada fechada. A seta compara esse volume com a média das 10 sessões anteriores, excluindo o próprio dia. A cotação pode ser mais recente. O volume do dia entra a partir das 16h30 de Nova Iorque nos EUA e das 18h00 de Paris na Europa. Sem 10 sessões anteriores ou com média nula, a variação fica indisponível. O montante negociado é uma aproximação pelo fecho ajustado vezes o volume.</p>
<p><b>Rentabilidade</b> · A tabela abre em YTD. Escolhe o prazo no cabeçalho e clica no valor para ver os dez períodos. A ordenação e o filtro «Rentabilidade selecionada» seguem o seletor. Combina filtros de prazos fixos em «Filtrar colunas». Os resumos setoriais, a Watch List e «Supera setor» continuam em YTD.</p><p>A Watch List abre com todas as ações marcadas. Podes ativar os filtros sem apagar as escolhas. A caixa mostra sempre a lista completa. O retorno YTD é a média simples dos retornos disponíveis no ano da referência, na moeda de cada ação, com o mesmo peso para todas. As datas das últimas cotações podem variar. A diferença compara essa média com o SPY em pontos percentuais. O sino compara decisões válidas ao carregar a página ou atualizar uma ação externa. Os avisos ficam neste navegador até serem lidos. O filtro de índice inclui a lista fixa. Limpa os filtros para voltar ao universo completo.</p>
<p>As barras comparam o mês anterior com o atual. Passa o cursor sobre as barras para consultar as contagens por categoria. Um travessão indica dados indisponíveis. A percentagem de compra serve para ordenar. A média e o número de opiniões servem para confirmar a Compra forte. A coluna dos analistas indica a opinião mais votada no período atual. Em caso de empate, mostra cada opinião empatada. A classificação automática continua a usar a média de consenso.</p>
<p><b>Bandeiras, flâmulas e cunhas</b> · As linhas delimitam a consolidação. Nas bandeiras e flâmulas, o mastro exige um movimento de pelo menos 6% em 3 a 15 sessões. A pausa dura de 6 a 25 sessões, com pelo menos duas alternâncias e recuo máximo de 60% do mastro. Na bandeira os limites são quase paralelos. Na flâmula convergem. A direção indica uma possível continuação do movimento inicial. As cunhas usam a amplitude inicial. O volume médio deve diminuir na consolidação. Só há alvo se o fecho romper a linha na direção esperada com volume pelo menos 20% acima da média da formação. A projeção parte da linha rompida. São consideradas ruturas das últimas dez sessões. Um toque no alvo ou um fecho de regresso ao nível rompido anula a projeção. São critérios experimentais, sem probabilidade de sucesso estimada.</p>
<p>Potencial bruto = (preço alvo ÷ preço atual − 1) × 100, calculado separadamente para a formação e para a média dos analistas. Comparam-se 1, 3 e 6 meses de calendário. Os extremos usam 2, 4 e 5 sessões de cada lado, respetivamente. A rutura de retângulo usa até 40 sessões anteriores dentro da janela. O maior alvo ativo tem prioridade e os empates favorecem a janela longa. Sem alvo ativo, a coluna Preço alvo indica a direção da formação. Sinais opostos aparecem como «Mista». «Indefinida» indica uma formação sem direção confirmada. Sem formação, mostra-se a tendência de Alta ou Baixa das médias de 50 e 200 sessões. Se for lateral ou desconhecida, aparece --. A direção descreve o padrão, mesmo que a projeção já tenha sido atingida. O potencial técnico fica em --. O máximo de 52 semanas fica na sua própria coluna. O ganho/risco e o potencial em ATR usam o alvo apresentado. A pontuação continua a usar 120 sessões. Valores negativos indicam queda. O travessão indica dados insuficientes ou ausência de alvo. Sem prazo, custos, impostos ou efeito cambial. Não há garantia de lucro.</p>
<p><b>Minhas ações</b> · Usa «+ Minhas ações» na coluna Ação e clica novamente para remover. A caixa de seleção continua a controlar a Watch List. As duas listas ficam guardadas neste navegador. A média YTD dá o mesmo peso a cada ação com retorno disponível.</p><p>Cada setor mostra até 10 ações, primeiro as de Compra forte e depois as de Compra, pela ordem indicada. Os filtros de coluna combinam-se entre si e com os restantes filtros. A ordenação escolhida muda só a apresentação das linhas. Os valores em falta ficam no fim. O limite de ganho/risco aplica-se também à Watch List e à pesquisa. Usa o valor antes do arredondamento e exclui ações sem rácio. O navegador guarda a vista, a ordem e os filtros de coluna. A vista Resumo destaca os principais indicadores. A vista Completa mostra todas as colunas. O CSV abrange todas as páginas filtradas. As ações ★ da lista fixa que passam nos filtros podem aparecer fora das dez primeiras. A seta mede lugares ganhos ou perdidos entre todas as ações analisadas do setor, incluindo entradas e saídas. A sessão de referência segue o calendário do SPY. Os totais incluem ações fora do índice. YTD mede a variação desde o último fecho do ano anterior até à última sessão comum. Cada caixa compara os fechos ajustados do ETF setorial e do SPY, que acompanha o S&amp;P 500. A diferença é expressa em pontos percentuais (p.p.). A comparação de cada ação usa a rentabilidade na sua moeda local. Seleciona uma linha para ver os indicadores.</p></details></dialog><p id=info></p><details id=qDados><summary id=qTitulo></summary><div id=qConteudo></div></details><dialog id=rent15 aria-labelledby="titulo15"><div id=conteudo15></div></dialog><dialog id=pontos17 aria-labelledby=tit17><form method=dialog><button style="float:right">Fechar ×</button></form><div id=resumo17></div></dialog><dialog id=hist14><form method=dialog><button style="float:right">Fechar ×</button></form><div id=hCorpo></div></dialog><div id=estado role=status style="margin:12px 0;line-height:1.6"></div><h2 style="margin:8px 0">Setores <button id=setores26 aria-controls="sec"></button></h2><div class=g id=sec></div>
<button id=watch></button><button id=minhas79></button><small id=memoria role=status></small>
<dialog id=ficha><form method=dialog><button>Fechar ×</button></form><div id=corpo></div></dialog>
<h2 id=tit></h2><div class="guia"><span id=referencia></span>　<b class="subiu">↑ Subiu</b>　<b class="desceu">↓ Desceu</b>　= Manteve　— Sem comparação</div><div class="filtros"><div><div id=caps role="group" aria-label="Capitalizações, seleção múltipla"></div><small>Podes combinar várias categorias. Escolhe «Todas» para retirar o filtro.</small></div><label><input type="checkbox" id="minGR1" autocomplete="off"> Ganho/risco &gt; 1</label><label><input type="checkbox" id="minGR15" autocomplete="off"> Ganho/risco ≥ 1,5</label><label><input type="checkbox" id="minGR" autocomplete="off"> Ganho/risco ≥ 2</label>
<select id=universo aria-label="Índice ou combinação de índices"><option value="msci+ftse100+600+nasdaq100" selected>MSCI World (amostra) + FTSE 100 + S&amp;P 600 + Nasdaq-100</option><option value="todos">Todos os índices</option><option value="500">S&amp;P 500</option><option value="400">S&amp;P 400</option><option value="600">S&amp;P 600</option><option value="nasdaq100">Nasdaq-100</option><option value="ftse100">FTSE 100</option><option value="msci">MSCI World (proxy)</option><option value="500+ftse100">S&amp;P 500 + FTSE 100</option><option value="500+msci">S&amp;P 500 + MSCI</option><option value="ftse100+msci">FTSE 100 + MSCI</option></select>
<button id=abrirSetor hidden></button><button id=limpar>Limpar filtros</button><small id=cobertura></small></div>
<div class="controlo"><button id="exportar" disabled>Exportar CSV</button><div id=prioridades></div><button id=resetOrdem>Ordem inicial</button><details><summary>Filtrar colunas</summary>
<select id=campoFiltro aria-label="Escolher coluna"></select> <span id=valoresFiltro></span> <small id=erroFiltro class=n></small></details></div>
<style>
#painel26{justify-content:flex-end}
#tab .sinal26{overflow-wrap:normal;word-break:normal;hyphens:none;white-space:normal;padding-inline:5px}
#tab .faixa85{display:inline-grid;max-width:100%;text-align:center;line-height:1.22}
#tab .nivel85{display:block;padding:3px 0}
#tab .nivel85 small{display:block;font-size:10px;color:#455d6c}
#tab .nivel85+.nivel85{border-top:1px solid #cbd9de}
#tab .max67,#tab .iso67{white-space:nowrap;font-size:clamp(10px,.82vw,13px)}
#tab .iso67{font-size:10px;font-weight:500}
#linhas66{overflow:auto}
#duelo66 #linhas66 table{min-width:var(--tam67)}
#duelo66 #linhas66 tr>:first-child{width:24%;position:sticky;left:0;background:#eaf1f4;color:#16384a}
#duelo66 #linhas66 th:first-child{color:white;background:#153d52}
#duelo66 #ctrl66 label{margin-left:4px}
#duelo66 #top66 button{font-size:12px}
#duelo66 #top66{gap:5px}
#duelo66 #titulo66{margin-right:auto}
#duelo66 #top66 button:disabled{opacity:.55}
#duelo66 #normNota{color:#075c60;display:block;margin:4px 0}
#modo66,#faixa66 button,#tab .pick66,#duelo66 button{font:600 13px system-ui;background:#fff;color:#17445a;border:1px solid #b6ccd3;padding:6px 10px;margin:0;border-radius:7px}
#modo66,#faixa66 #ver66,#tab .pick66[aria-pressed=true],#duelo66 button[aria-pressed=true]{background:#07675f;color:white}
#faixa66:not([hidden]),#top66,#ctrl66,#pares66{display:flex;flex-wrap:wrap;align-items:center;gap:7px}
#faixa66{position:sticky;top:0;z-index:9;background:#e3f4ef;padding:9px;border:1px solid #a2ccc4;border-radius:9px}
#faixa66 button:disabled,#tab .pick66:disabled{opacity:.48;cursor:default}
#minhas79{background:#164d48;border-color:#164d48}
#minhas79[aria-pressed=true]{border-color:#27ba99}
#tab .minha79{display:block;margin:4px 0 0;background:white;border:1px solid #a9cac3;color:#155951;font:600 11px system-ui;border-radius:6px;padding:4px;max-width:100%;white-space:normal;line-height:1.2}
#tab .minha79[aria-pressed=true]{background:#def4ec;border-color:#60a48f;color:#074e45}
#tab .minha79:hover{border-color:#007769}
#tab .pick66{margin-top:4px;display:block;font-size:11px;padding:4px 5px}
#duelo66{color:#153449;width:min(910px,95vw);box-sizing:border-box;padding:0;border:0;border-radius:14px;max-height:92vh;box-shadow:0 14px 50px #14263344}
#duelo66::backdrop{background:#0a203c99}
#top66{justify-content:space-between;position:sticky;top:0;background:#12384c;color:white;padding:12px 16px;z-index:2}
#duelo66 h2{font-size:19px;margin:0;color:white}
#duelo66 h3{margin:16px 0 7px;font-size:16px}
#miolo66{padding:0 18px 18px}
#duelo66 p{line-height:1.45;margin:7px 0}
#texto66{background:#e9f6f3;border-left:4px solid #00756e;padding:10px 14px;margin:12px 0}
#texto66 strong{font-size:17px}
#duelo66 table{table-layout:fixed;font-size:14px}
#duelo66 tr{cursor:default}
#duelo66 tr>*{padding:8px;min-width:0;overflow-wrap:anywhere;text-align:right;font-variant-numeric:tabular-nums;white-space:normal}
#duelo66 tr>:first-child{text-align:left;width:37%}
#duelo66 th{font-size:14px;background:#153d52;color:white;position:static}
#duelo66 tr:nth-child(even){background:#f3f7f9}
#duelo66 .bom66{background:#d8f4e8;color:#006047;font-weight:700}
#duelo66 details{margin:10px 0;font-size:13px}
#duelo66 summary{cursor:pointer;color:#00665f}
#ctrl66 label{margin-left:auto;display:flex;align-items:center;gap:6px}
#graf66 svg{display:block;width:100%;touch-action:pan-y}
#leg66{display:flex;flex-wrap:wrap;gap:12px;font-weight:650;margin-top:8px}
#duelo66 small{line-height:1.45}
@media(max-width:600px){#miolo66{padding:0 9px 10px}#duelo66 tr>*{padding:6px 4px;font-size:12px}#duelo66 h2{font-size:16px}#ctrl66 button{padding:5px 7px}#duelo66 tr>:first-child{width:32%}}
</style>
<style>
#anoTop68{background:#0c645c;color:white;font-weight:650}
#lista68{width:min(940px,96vw);max-height:91vh;border:none;border-radius:13px;padding:0;color:#16394c;box-sizing:border-box;box-shadow:0 20px 65px #12354844}
#lista68::backdrop{background:#06213599}
#lista68 header,#op68{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
#lista68 header{justify-content:space-between;padding:12px 16px;background:#12384c;color:white}
#lista68 h2{font-size:19px;margin:0;color:white}
#lista68 button{font:600 13px system-ui;padding:8px 11px;border:1px solid #a9c3cc;border-radius:7px;background:white;color:#153d52;margin:0}
#lista68 #csv68{background:#00685e;color:white;margin-left:auto}
#lista68 select{margin:0;font-size:16px;font-weight:700;padding:6px 12px}
#area68{padding:12px 16px}
#op68{position:sticky;top:0;background:white;z-index:5;padding:6px 0}
#estado68{font-size:13px;background:#e9f5f3;border-left:4px solid #087a6c;padding:9px;margin:8px 0;line-height:1.5}
#lista68 table{font-size:14px;table-layout:fixed}
#lista68 tr{cursor:default}
#lista68 tr>*{min-width:0;position:static;white-space:normal;overflow-wrap:anywhere;padding:8px;text-align:left;font-variant-numeric:tabular-nums}
#lista68 th{background:#143b50;color:white;font-size:13px}
#lista68 tr>:first-child{width:7%;text-align:center}
#lista68 tr>:nth-child(3){width:15%}
#lista68 tr>:nth-child(n+4){width:20%;text-align:right;font-weight:700}
#lista68 tbody tr>:last-child{background:rgba(0,126,110,.06)}
#lista68 th:last-child{background:#08655f}
#lista68 th small{display:block;color:white;font-size:11px}
#lista68 tbody tr:nth-child(even){background:#f3f7f9}
#lista68 tbody tr:first-child{background:#ddf4eb;font-weight:700}
#lista68 details{font-size:13px;line-height:1.5;margin:11px 0}
#lista68 summary{cursor:pointer;color:#05685d}
@media(max-width:570px){#lista68 tr>*{padding:6px 3px;font-size:12px}#area68{padding:9px}#lista68 #csv68{margin:0}#lista68 h2{font-size:16px}#lista68 tr>:nth-child(n+4){width:21%}#lista68 tr>:nth-child(3){width:14%}}
</style>
<dialog id="lista68" aria-labelledby="h68">
<header><h2 id="h68">Ranking anual · S&amp;P 500</h2><button id="sair68">Fechar ×</button></header>
<div id="area68">
<div id="op68"><label for="ano68">Ano</label><select id="ano68"></select><label for="quant68">Empresas</label><select id="quant68"></select><button id="csv68">Exportar CSV</button><button id="todos68">CSV · Todos os anos</button></div>
<small>O CSV inclui o número de empresas selecionado por ano.</small><div id="estado68" aria-live="polite"></div>
<details><summary>Como se calcula o retorno e quais são as fontes?</summary>
<p>Consideram-se os membros do S&amp;P 500 no fecho da última sessão indicada. O retorno em USD corresponde à variação entre os fechos ajustados de ambas as datas, incluindo dividendos e desdobramentos. Para uma empresa que entrou durante o ano, conta também o período anterior à entrada. Se houver várias classes, apresenta-se a de melhor retorno.</p>
<p>Excluem-se empresas sem os dois fechos comparáveis, incluindo novas entradas em bolsa sem cotação no final do ano anterior. A lista é independente da Watch List e dos filtros. Os símbolos e nomes podem refletir alterações societárias.</p>
<p>O ano seguinte acompanha a mesma ação, mesmo fora do Top 50. As duas colunas usam os fechos ajustados do respetivo período. Não se atribui retorno zero a uma empresa sem fechos comparáveis. Uma saída de bolsa ou aquisição pode impedir o cálculo.</p>
<p>Retornos seguintes até 2025 · <a href="https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12" target="_blank" rel="noopener">Arquivo de dezembro de 2026</a>. A partir de 2026 · Yahoo Finance.</p>
<p>Histórico · <a href="https://github.com/Johnbrick123/sp500-data" target="_blank" rel="noopener">sp500-data</a> e <a href="https://github.com/fja05680/sp500" target="_blank" rel="noopener">composição histórica</a>. Atualizações do ano em curso · Yahoo Finance.</p></details>
<table><thead><tr><th>#</th><th>Empresa</th><th>Símbolo</th><th id="anoX83">Retorno (%)</th><th id="anoY83">Ano seguinte (%)</th></tr></thead><tbody id="dados68"></tbody></table>
</div></dialog>
<div id="faixa66" hidden><b id="quant66"></b><div id="pares66"></div><button id="ver66" disabled>Ver comparação</button><button id="sair66">Cancelar</button></div>
<dialog id="duelo66" aria-labelledby="titulo66">
<div id="top66"><h2 id="titulo66"></h2><button id="jpg67">JPEG</button><button id="pdf67">PDF</button><button id="fecha66">Fechar ×</button></div>
<div id="miolo66">
<p id="info66"></p><div id="texto66"></div>
<details><summary>Como se determina a vantagem</summary>
<p>Cada indicador disponível para todas as ações dá um voto à única líder. Um empate no indicador não atribui votos. A leitura global compara análise técnica, solidez financeira, percentagem de Compra e Compra forte, ganho/risco e menor ATR relativo. São necessários quatro critérios e uma vantagem de pelo menos dois votos sobre a segunda classificada. As pontuações financeiras estimadas aparecem com * e ficam fora da votação. Fechos em datas diferentes impedem a conclusão.</p>
<p>Para 1–3 meses comparam-se análise técnica e retornos a 1 e 3 meses. Para 3–12 meses comparam-se retornos a 6 e 12 meses e apoio dos analistas. Cada prazo exige os três dados e pelo menos duas vantagens. O longo prazo exige análise adicional. São regras descritivas, sem validação preditiva. O preço alvo técnico privilegia a projeção mais alta. A decisão e os pontos da tabela mantêm-se.</p>
</details>
<h3>Evolução comparada <span id="modoGraf69">· base 100</span></h3>
<div id="ctrl66"><label><input type="checkbox" id="ref66">S&amp;P 500 (SPY)</label><label><input type="checkbox" id="norm67">Normalizar pelo máximo histórico</label></div><small id="normNota"></small>
<div id="graf66"></div>
<h3>Indicadores lado a lado</h3>
<small>O verde assinala o valor mais favorável em cada linha. O traço indica dados indisponíveis.</small>
<div id="linhas66"></div>
</div></dialog>
<div id=ativos></div><div id=painel26><div class=opcoes26><button id="modo66" aria-pressed="false">Comparar ações</button><button id=res26>Resumo</button><button id=tudo26>Completa</button></div></div>
<div id=mobile26><select id=ord26 aria-label="Ordenar por"></select><button id=inv26></button><label>Retorno <select id=prazo26></select></label></div>
<div id=antes26 class=navega26></div><div id=tab></div><div id=depois26 class=navega26></div><div id=det></div><dialog id="comparar27"><form method=dialog><button style="float:right">Fechar ×</button></form><div id=opcoes27></div></dialog>
<script>const D=__RESUMO__;const $=i=>document.getElementById(i),e=x=>String(x??'—').replace(/[&<>"]/g,m=>'&#'+m.charCodeAt(0)+';'),pc=x=>x==null?'—':`<span class=${x>=0?'p':'n'}>${x.toFixed(1)}%</span>`;
function mostrarMercado(x){
 const zona=$('mercadoVix');
 if(!x){zona.textContent='Estado global do mercado · Dados do VIX ou S&P 500 indisponíveis';return}
 const f=z=>z.toFixed(2).replace('.',','),data=x.data.split('-').reverse().join('/');
 const nivel=['Muito baixo','Baixo','Normal','Elevado','Alto','Muito alto','Extremo','Excecional'][[12,15,20,25,30,40,60].filter(k=>x.v>=k).length];
 const p=x.pontos,H=p?.hist||[],q=H.at(-1)?.[1],delta=q-H.at(-2)?.[1];
 const estado=!p?'Pontuação indisponível':q>=85?'Muito favorável':q>=70?'Favorável':q>=55?'Neutro':q>=40?'Desfavorável':q>=20?'Muito desfavorável':'Extremo';
 const cor=x.atraso||!p?'#596674':q>=70?'#08634d':q>=40?'#895300':'#ae2937';
 const dia=d=>d.split('-').reverse().join('/');
 const linha=([nome,ref,a,op,b,max,ok])=>`<div class="regMerc"><span><b>${nome}</b> ${op==='>'?'acima de':'abaixo de'} ${ref}</span><span>${f(a)} ${a>b?'&gt;':a<b?'&lt;':'='} ${f(b)}</span><b style="color:${ok?'#08634d':'#8d453a'}">${ok?max:0} / ${max}</b></div>`;
 zona.innerHTML=`<style>
 #mercadoVix .regMerc{display:grid;grid-template-columns:minmax(220px,1fr) minmax(165px,auto) 65px;gap:6px;padding:7px 0;border-bottom:1px solid #e0eaed;font-size:13px;font-variant-numeric:tabular-nums}
 #mercadoVix .regMerc b:last-child{text-align:right}
 #mercadoVix summary{font-size:16px;padding:5px 0}
 #mercadoVix button{padding:4px 9px;font-size:12px;border-radius:7px}
 #mercadoVix button[aria-pressed=true]{color:white;background:#09685e}
 #mercadoVix svg{display:block;width:100%;height:80px;touch-action:pan-y}
 @media(max-width:620px){#mercadoVix .regMerc{grid-template-columns:1fr auto}#mercadoVix .regMerc span:first-child{grid-column:1/-1}}
#tab:not(.res26) table{min-width:1450px}
#tab:not(.res26){overflow:visible}
#tab:not(.res26) thead{position:sticky;top:var(--topo87,0px);z-index:5}
@media screen and (max-width:1500px){
 #tab:not(.res26){overflow-x:auto}
 #tab:not(.res26) thead{position:relative;top:auto;transform:translateY(var(--deslocamento87,0px))}
}
#tab .analiseVotos.mensal,.analiseVotos.mensal{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:3px;max-width:180px;margin:auto;text-align:center;color:#14394a;font-size:12px;line-height:1.3}
.mensal .mesA{background:#eef3f7;border-radius:5px;padding:3px 0}
.mensal .mesA+.mesA{background:#ddf4ef;color:#07594e}
.mensal .votosA{display:block;font-variant-numeric:tabular-nums}

.mensal .votosA{font-weight:750}
.mensal .grafA{display:flex;align-items:end;justify-content:center;height:32px;margin:3px auto}
.mensal .barraA{display:flex;flex-direction:column-reverse;width:22px;border-radius:3px;overflow:hidden}
.mensal .rodapeA{grid-column:1/-1;font-size:11px;font-weight:600}
#tab .mensal .mesA{hyphens:none}
#tab .parAlvos>div{min-height:24px}
#tab .parAlvos>div+div{font-size:.94em}
#tab .alvo27{text-align:center}
#tab.res26 .alvo27{text-align:left}
#tab .parAlvos>div:first-child{min-height:46px;align-content:center}
#tab.res26 .parAlvos>div:first-child{align-content:center}
#tab.res26 td:nth-child(15){border-left:1px solid #d5e1e6}
 </style>
 <div style="display:flex;gap:10px;justify-content:space-between;flex-wrap:wrap"><b>Estado global do mercado · EUA</b><small>${D.demo?'Simulação':'Yahoo Finance'} · ${data}${x.reserva?' · Último estado válido · atualização falhou':x.atraso?' · Dados anteriores à sessão':''}</small></div>
 <details><summary><strong style="color:${cor}">${estado}${p?' · '+q+'/100':''}</strong> ${p?' · '+(delta>0?'+':'')+delta+' pts':''} <small> · Ver critérios</small></summary>
 ${p?`<p>Pontos atribuídos na última sessão disponível. Cada condição cumprida recebe a totalidade dos pontos indicados. Os cálculos usam valores sem arredondamento.</p>
 ${p.linhas.map(linha).join('')}
 <p><b>Total · ${q}/100</b> · Sessão anterior · ${H.at(-2)[1]}/100</p>
 <small>0–19 Extremo · 20–39 Muito desfavorável · 40–54 Desfavorável · 55–69 Neutro · 70–84 Favorável · 85–100 Muito favorável</small>`:'<p>Histórico comum insuficiente ou dados em falta para o S&P 500, Nasdaq-100, VIX ou VXN.</p>'}
 <p>Indicador informativo do mercado dos EUA. Não altera as decisões das ações. SMA é a média móvel simples nas últimas sessões indicadas.</p>
 <p>VIX ${f(x.v)} · ${nivel} · ${x.r>0?'+':''}${f(x.r)}% · SMA20 ${f(x.media)} · S&P 500 ${f(x.sp)} · SMA50 ${f(x.curta)} · SMA200 ${f(x.longa)}</p>
 <p>Volatilidade estimada do S&P 500 · ±${f(x.v/Math.sqrt(252))}% por sessão · ±${f(x.v*Math.sqrt(30/365))}% em 30 dias. Um desvio-padrão, sem garantia de limites.</p>
 <small>O sino compara as duas últimas sessões do VIX. Assinala subidas acima de 20, 25, 30 e 40, regresso abaixo de 20, cruzamentos da SMA20, subidas superiores a 15% e quedas superiores a 10% com fecho anterior acima de 30.</small></details>
 ${p?`<div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap"><small style="margin-right:auto" id=leituraMerc></small><small>Sessões</small>${[30,90,365].map(k=>'<button type="button" id="perMerc'+k+'">'+k+'</button>').join('')}</div>
 <div style="display:flex;align-items:stretch;gap:8px"><small style="display:flex;flex-direction:column;justify-content:space-between;text-align:right"><span>100</span><span>50</span><span>0</span></small><div id=grafMerc style="flex:1;min-width:0;cursor:crosshair" tabindex="0" aria-label="Evolução da pontuação. Use as setas esquerda e direita para consultar as sessões."></div></div>
 <small id=datasMerc style="display:flex;justify-content:space-between;margin-left:29px"></small>`:''}`;
 if(p){
  function desenhar(k){
   const g=$('grafMerc'),h=H.slice(-k),last=h.length-1,X=i=>1000*i/last,Y=i=>104-h[i][1];
   for(const j of [30,90,365])$('perMerc'+j).setAttribute('aria-pressed',String(j===k));
   const pts=h.map((_,i)=>X(i)+','+Y(i)).join(' ');
   g.innerHTML=`<svg viewBox="0 0 1000 108" preserveAspectRatio="none" aria-hidden="true"><path d="M0 4H1000 M0 54H1000 M0 104H1000" stroke="#c7dadd" stroke-dasharray="4 4"/><polygon points="0,104 ${pts} 1000,104" fill="#0f8877" opacity=".09"/><polyline points="${pts}" fill="none" stroke="#08786d" stroke-width="1.7" stroke-linejoin="round" vector-effect="non-scaling-stroke"/><line id=cursorMerc y1="0" y2="108" stroke="#245776" vector-effect="non-scaling-stroke"/></svg>`;
   $('datasMerc').innerHTML='<span>'+dia(h[0][0])+'</span><span>'+h.length+' sessões</span><span>'+dia(h[last][0])+'</span>';
   let i=last;
   function apontar(j){
    i=Math.max(0,Math.min(last,j));
    for(const a of ['x1','x2'])$('cursorMerc').setAttribute(a,X(i));
    $('leituraMerc').textContent=dia(h[i][0])+' · '+h[i][1]+'/100';
   }
   g.onpointerdown=g.onpointermove=ev=>{const r=g.getBoundingClientRect();apontar(Math.round(last*(ev.clientX-r.left)/r.width))};
   g.onpointerleave=ev=>{if(ev.pointerType==='mouse')apontar(last)};
   g.onkeydown=ev=>{if(['ArrowLeft','ArrowRight'].includes(ev.key)){ev.preventDefault();apontar(i+(ev.key==='ArrowLeft'?-1:1))}};
   apontar(last)
  }
  for(const k of [30,90,365])$('perMerc'+k).onclick=()=>desenhar(k);
  desenhar(30)
 }
}
mostrarMercado(D.mercado);
function fmtYtd(x,unidade='%'){
 if(!Number.isFinite(x))return '—';
 return `<b class="${x<0?'n':x>0?'p':''}">${x>0?'+':''}${x.toFixed(2).replace('.',',')}${unidade}</b>`
}
$('info').innerHTML=(D.demo?'<b class=n>DEMONSTRAÇÃO · Cotações e sinais fictícios. Estatísticas históricas reais da versão 13.</b> ':'')+`S&amp;P 500 (SPY) YTD · ${fmtYtd(D.sp)}. <small>Alvos 1M/3M/6M · v83</small> · Regras automáticas; não é aconselhamento financeiro.`;
const estado=$('estado');
estado.innerHTML='<b>'+D.analisadas+' de '+D.total+' com sinal completo</b> · '+D.parciais81+' com análise parcial · Gerado em '+e(D.gerado)+(D.ncache75?' · <b>'+D.ncache75+' sinais com fecho em cache</b>':'');
for(const s of D.setores){const d=document.createElement('div');d.className='c';d.setAttribute('role','button');d.tabIndex=0;d.onkeydown=ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();d.click()}};d.innerHTML=`<b>${e(s.nome)}</b><br>Setor (${e(s.etf)}) YTD · ${fmtYtd(s.ytd)}<br>S&amp;P 500 (SPY) YTD · ${fmtYtd(s.referencia)}<br>Diferença · ${fmtYtd(s.rel,' p.p.')}<br><span class="batem">${s.batem==null?'Comparação indisponível':s.batem+' ações superam o setor'}</span><br><span class="sinais"><b>Compra forte · ${s.fortes}</b><br>Compra · ${s.compras}</span>`;d.onclick=()=>mostrar(s.nome);$('sec').appendChild(d)}
const setoresPT={'Information Technology':'Tecnologia','Energy':'Energia','Materials':'Materiais','Industrials':'Indústria','Consumer Discretionary':'Consumo discricionário','Consumer Staples':'Consumo básico','Health Care':'Saúde','Financials':'Finanças','Communication Services':'Comunicações','Utilities':'Serviços públicos','Real Estate':'Imobiliário'};
setoresPT.Outro='Sem setor identificado';
const cores=Object.fromEntries(Object.keys(setoresPT).map((k,i)=>[k,['#335ac7','#b85b08','#8d45af','#53647a','#ba367a','#648016','#007f73','#1476a9','#704acb','#9a7500','#9b4430','#657888'][i]]));
D.setores.forEach((s,i)=>{const c=$('sec').children[i];if(c.style)c.style.borderLeft="6px solid "+cores[s.nome];c.firstElementChild.textContent=setoresPT[s.nome];c.onclick=()=>{D.pedido=s.nome}});
$('watch').innerHTML='<b>☑ Watch List</b><br>A carregar ações…';
$('minhas79').textContent='Minhas ações · A carregar…';
$('minhas79').onclick=()=>{D.pedido='minhas79'};
$('sec').prepend($('minhas79'),$('watch'));
$('watch').onclick=()=>{D.pedido='watch'};

$('tit').textContent='A carregar ações…';
</script><script>Object.assign(D,__DADOS__);
const ensaio14=[[5, "≤ −3", 639182, 0.001569536668417305, 0.001223323965321432, 0.5118151011761908, 0.001935535628505534, -0.0003659989600882289, 0.488884230156669, -0.03742728576299991, -0.7153107502882552], [5, "−2 a 2", 340400, 3.78772343999402e-05, 4.76978693619845e-06, 0.5000411280846063, 0.0008489479133338524, -0.0008110706789339122, 0.4811339600470035, -0.03560808523283032, -0.7038257364334244], [5, "3", 123815, 0.0001837780577209116, -5.40292767202688e-05, 0.4993821427129185, 0.0007088934854306999, -0.0005251154277097881, 0.4815248556313855, -0.03466128396536908, -0.6577541329914067], [5, "4", 92433, -0.0005641347213859402, -0.0007189266874612077, 0.4924539937035474, 0.0003714215798719234, -0.0009355563012578635, 0.4792011511040429, -0.03483226435935551, -0.5832008739627925], [5, "5", 147269, -5.909257086420026e-05, -0.0003373114027350743, 0.4963570065662156, 0.0006036989334690337, -0.000662791504333234, 0.479612138331896, -0.03421476107327887, -0.4818495764489202], [5, "6", 116977, -0.001185968825975588, -0.0005279962400894789, 0.4938064747770929, -0.0002286330098018899, -0.0009573358161736984, 0.4843088812330629, -0.0336745316631127, -0.765380098113451], [5, "7", 106082, -0.000740100837240053, -0.0006381054147777121, 0.4932316509869724, 0.000582921696455893, -0.001323022533695946, 0.4772345921079919, -0.0336010853691879, -0.5498397302648601], [5, "8", 68668, -0.0006021606073579767, -0.0004727073915182789, 0.493839925438341, -0.0002650520626141656, -0.0003371085447438108, 0.4871119007397914, -0.03038774465726542, -0.5430312301824771], [5, "9", 40992, -0.0004064959895568132, -0.0006276719740632153, 0.4926814988290398, 0.0007566071283751853, -0.001163103117931998, 0.4730191256830601, -0.03192936428730798, -0.5430312301824771], [5, "≥ 10", 23364, -0.0009965433084849675, -0.0003144211264560215, 0.4960195172059579, 0.0003484728404605456, -0.001345016148945513, 0.4744478685156651, -0.02903810731492127, -0.5430312301824771], [10, "≤ −3", 634456, 0.003827301201093371, 0.002996497938241083, 0.5202724854048193, 0.004559128401981498, -0.0007318272008881274, 0.4835055543646841, -0.06092310631309614, -0.7153107502882552], [10, "−2 a 2", 339112, 0.001450828798546345, 0.0009508907969751901, 0.5062516218830357, 0.003021295776066221, -0.001570466977519876, 0.4748578640685083, -0.05930304123017126, -0.7209000983864637], [10, "3", 123442, 0.001270371684695565, 0.0003485655862965897, 0.5020819494175403, 0.002947890929302548, -0.001677519244606983, 0.4719139352894477, -0.05740107111169985, -0.7176972337862142], [10, "4", 92316, 0.001244315384254181, -2.775580188463245e-05, 0.4996858616057888, 0.002450924827396104, -0.001206609443141923, 0.4750205814810001, -0.05741749453512574, -0.746277852949353], [10, "5", 146850, 0.0005797079724064603, -0.000268886890466391, 0.498106911814777, 0.002491152511622192, -0.001911444539215732, 0.4713040517534899, -0.05670592259299396, -0.7259138676859255], [10, "6", 116870, 0.0001983421246830743, 0.0001607482954171235, 0.5014374946521777, 0.00177776472356303, -0.001579422598879956, 0.4788055103961667, -0.05519106676898626, -0.793623158850038], [10, "7", 105818, -0.0003245046437409517, -0.0009995002498749406, 0.4929029087678845, 0.002311354827901879, -0.002635859471642831, 0.4685970250807991, -0.05558023099772773, -0.6021492444910601], [10, "8", 68625, 0.0004375637616660357, 0.0002704080390598662, 0.5019453551912568, 0.001209318072755561, -0.000771754311089525, 0.479431693989071, -0.05017077791651812, -0.5430312301824771], [10, "9", 40905, 0.0002309735609468413, -0.0004195569467349003, 0.4970052560811637, 0.002308096015302422, -0.002077122454355581, 0.4697958684757365, -0.05276342036146946, -0.5430312301824771], [10, "≥ 10", 23353, 0.001133900684670754, 0.001452371682050257, 0.5129105468248191, 0.001416193639675925, -0.0002822929550051708, 0.49227080032544, -0.04697233032026583, -0.5430312301824771], [20, "≤ −3", 628146, 0.01040674774893601, 0.006414465340580544, 0.5286955580390547, 0.01061450240910554, -0.0002077546601695234, 0.4782789351520188, -0.09320789975210142, -0.7394206118479688], [20, "−2 a 2", 335469, 0.005775625547595261, 0.002321078562615764, 0.5105121486635129, 0.008856032824521866, -0.003080407276926604, 0.4662308588871103, -0.09098091627175688, -0.7430760347254664], [20, "3", 122396, 0.002858854116320976, -0.0004228552638105842, 0.498129023824308, 0.00696081385389793, -0.004101959737576954, 0.4614611588614007, -0.08923369593898614, -0.7459609153534695], [20, "4", 91633, 0.003125949216729716, 0.0002159385290982918, 0.5011185926467538, 0.007179509896520035, -0.00405356067979032, 0.4607728656706645, -0.08891995947372243, -0.7958597616417061], [20, "5", 145828, 0.001207882413699017, -0.001792317127608467, 0.4912842526812409, 0.005704154216668319, -0.004496271802969303, 0.4577035960172258, -0.08839903586943164, -0.7463514640107821], [20, "6", 116106, 0.002102896940663783, 0.0001182064829611251, 0.5005942845330991, 0.00598179568064193, -0.003878898739978147, 0.4626634282466022, -0.08550960043931242, -0.812121027789602], [20, "7", 105244, 0.0003186769622323176, -0.00217669566184836, 0.488873474972445, 0.005465598595039229, -0.005146921632806912, 0.4543821975599559, -0.0863079137681084, -0.7419971633361864], [20, "8", 68127, 0.002599552216581062, 0.001507696326245922, 0.5081392105919826, 0.005649404597853948, -0.003049852381272884, 0.4675238892069223, -0.07837890926829323, -0.6045005104905261], [20, "9", 40712, 0.0006668646804794562, -0.001003125166155416, 0.4942277461190804, 0.005267908887107457, -0.004601044206628001, 0.4551237964236589, -0.08204201979356562, -0.6045005104905261], [20, "≥ 10", 23222, 0.003549562798086992, 0.003734548834073981, 0.5204116785806563, 0.005603841943011451, -0.002054279144924458, 0.4805356989062096, -0.07327844693911165, -0.5430312301824771], [60, "≤ −3", 605266, 0.03217393665894885, 0.02173851425460782, 0.555347566194037, 0.03557577743308685, -0.003401840774138003, 0.4673647619393787, -0.1681836491860449, -0.8595509442087282], [60, "−2 a 2", 323882, 0.0197672976952061, 0.01114135830225615, 0.5294983975645451, 0.03002041091627676, -0.01025311322107066, 0.4470825794579507, -0.1649386442303345, -0.839745633081442], [60, "3", 118223, 0.01506229749400042, 0.006448208496095287, 0.5170652072777717, 0.0288464118672404, -0.01378411437323998, 0.4340695127005743, -0.163038465308526, -0.8152380897885277], [60, "4", 88242, 0.01080336022801506, 0.00131891104337023, 0.5033884091475714, 0.0263158146719112, -0.01551245444389614, 0.4307245982638653, -0.165869523529415, -0.8426574224802568], [60, "5", 140748, 0.01322341583745332, 0.00326480775395388, 0.5090019041123142, 0.0281494416813407, -0.01492602584388739, 0.4279989768948759, -0.161135288289981, -0.8038095292590913], [60, "6", 112475, 0.01246930425284352, 0.003477294054973434, 0.5095265614581018, 0.02652573557477299, -0.01405643132192948, 0.4290375639030896, -0.158783702996254, -0.812121027789602], [60, "7", 101170, 0.01180648669016572, 0.002910577160410432, 0.5086685776415933, 0.02760857695671608, -0.01580209026655036, 0.4247899574972818, -0.1570784463224597, -0.8343429643403657], [60, "8", 66173, 0.01111900103391037, 0.004500897950910687, 0.5139256192102519, 0.02640117581993979, -0.01528217478602942, 0.424312030586493, -0.1461853384014595, -0.7419237629614901], [60, "9", 38998, 0.01041848554253771, 0.00420958668333149, 0.5122570388225037, 0.02786996437029406, -0.01745147882775635, 0.419252269347146, -0.1494675594925668, -0.8038095292590913], [60, "≥ 10", 22543, 0.0126890389651773, 0.007030363076691915, 0.5240651199929025, 0.02671179132294785, -0.01402275235777056, 0.4295346670806902, -0.1362605310261085, -0.6896231377051922]];
const pp14=v=>Number.isFinite(v)?'<b class="'+(v<0?'n':'p')+'">'+(v>0?'+':'')+num(v)+'</b>':'—';
function painel14(a){
 const ficha=(rotulo,valor)=>'<div><small>'+rotulo+'</small><strong>'+valor+'</strong></div>';
 return `<section class="aux14"><div class="grid14">${[1,3,6].map(m=>ficha('FR '+m+'M · p.p.',pp14(a['fr'+m]))).join('')}${ficha('ADX · 14 sessões',num(a.adx))}${ficha('Máximo · 52 semanas',num(a.max52))}${ficha('Mínimo · 52 semanas',num(a.min52))}${ficha('Abaixo do máximo',a.dist52==null?'—':num(a.dist52)+'%')}</div>
 <small>FR compara o retorno ajustado da ação com o SPY em datas comuns, em moedas locais, sem conversão cambial. Referência · ${e(a.refFR)}. O ADX mede a intensidade da tendência, sem indicar a direção. O máximo usa 252 sessões. Estes indicadores não alteram os pontos.</small>
 ${a.alertaFX?'<p>'+e(a.alertaFX)+'</p>':''}${a.serie?'<button id="verHist14">Histórico desta pontuação</button>':''}</section>`
}
function resumo17(a){
 const total=estadoAcao(a), falta=9-total, bruto=a.pontos;
 const sinais=a.ind.map(x=>x[2]);
 const nomes=['EMA20','PPO','MACD','Momento','RSI','Estocástico','OBV'];
 const causas=['Preço ≤ EMA20','PPO ≤ 0','MACD ≤ linha de sinal','Preço não superou o de há 10 sessões',
 sinais[4]===0?'RSI entre 45 e 50':Number(a.rsiAtual??a.ind[4][1])>70?'RSI acima de 70':'RSI abaixo de 45',
 sinais[5]===0?'%K acima de 80':'%K ≤ %D','OBV sem subida em 20 sessões'];
 const itens=sinais.map((v,i)=>[nomes[i],v,causas[i],1]);
 itens.push(['Tendência',({Alta:2,Baixa:-2,Lateral:0})[a.tendencia],a.tendencia==='Baixa'?'Preço < SMA50 < SMA200':'Sem alinhamento de alta',2],
 ['Formação · 120 sessões',a.pontosFormacao,a.formacao,2]);
 const bons=itens.filter(x=>x[1]>0),outros=itens.filter(x=>x[1]<=0);
 const soma=bons.reduce((n,x)=>n+x[1],0);
 const perda=soma-bruto;
 const pt=n=>n===1?'1 ponto':n+' pontos';
 const resumo=falta===0?'Máximo atingido':(falta===1?'Falta ':'Faltam ')+pt(falta)+' para 9';
 const extras=bruto<0?'O estado parte de 0. Para chegar a 9, o saldo técnico precisa de subir '+pt(9-bruto)+'.':bruto>9?'O estado apresentado tem o limite de 9.':'';
 $('resumo17').innerHTML=`<h2 id="tit17">${e(a.t)} · Análise técnica · ${total}/9</h2><b>${resumo}</b>
 <p class="saldo17">Ganhos +${soma} &nbsp;−&nbsp; penalizações ${perda} &nbsp;=&nbsp; <strong>${bruto}</strong> pontos técnicos</p>
 ${extras?'<small>'+extras+'</small>':''}
 ${bons.length?'<h3>Pontos obtidos</h3><div class="bons17">'+bons.map(([k,v])=>'<span>'+k+' +'+v+'</span>').join('')+'</div>':''}
 ${outros.length?'<h3>'+(falta?'O que limita a pontuação':'Restantes critérios')+'</h3>'+outros.map(([k,v,m,max])=>`<div class="linha17"><b>${k}</b><span>${e(m)}</span><strong class="${v<0?'n':''}">${v<0?'−'+(-v):'0'}</strong></div>`).join(''):''}
 ${falta?'<small>Um indicador favorável vale +1. A tendência e a formação de alta valem +2 cada. Passar de −1 para +1 recupera 2 pontos.</small>':''}`;
 $('pontos17').showModal()
}
function botao18(a){
 const f=a.piotro;
 return '<button class="f18" title="Solidez financeira · Ver os nove critérios de Piotroski">'+(!f?.n?'—':f.n===9?String(f.total):a.fscore.toFixed(1).replace('.',',')+'*<small>'+f.total+'/'+f.n+'</small>')+'</button>'
}
function detalhe18(a){
 const f=a.piotro;
 const nomes=['Rentabilidade do ativo (ROA) positiva','Fluxo operacional / ativo inicial positivo','ROA superior ao anterior','Fluxo operacional / ativo inicial superior ao ROA','Dívida de longo prazo / ativo médio inferior ao anterior','Liquidez corrente superior à anterior','Sem emissão de ações ordinárias','Margem bruta superior à anterior','Rotação do ativo superior à anterior'];
 const linhas=nomes.map((nome,j)=>{
  const ok=f?.sinais[j], [x,y]=f?.valores[j]||[];
  const fmt=v=>[5,8].includes(j)?v.toFixed(3).replace('.',','):num(100*v)+'%';
  const motivo=ok==null?'Sem dados':j===6?(ok?'Sem emissão':'Houve emissão'):fmt(x)+' '+(x===y?'=':x>y?'&gt;':'&lt;')+' '+fmt(y);
  return `<div class="linha17"><b>${nome}</b><span>${motivo}</span><strong class="${ok==null?'':ok?'p':'n'}">${ok==null?'—':ok?'+1':'0'}</strong></div>`
 });
 $('resumo17').innerHTML=`<h2 id="tit17">${e(a.t)} · Solidez financeira · Piotroski F-Score${f?.n&&f.n<9?' (estimativa)':''}</h2>
 <b>${f?.n?f.total+' de '+f.n+' critérios cumpridos · '+(f.n===9?f.total:a.fscore.toFixed(1).replace('.',',')+'*')+'/9':'Sem critérios avaliáveis'}</b>
 <p>${D.demo?'Dados fictícios':'Yahoo Finance'}${f?.data?' · Exercício terminado em '+e(f.data):''}</p>
 ${f?.n&&f.n<9?'<p>* '+f.total+' ÷ '+f.n+' × 9. Os critérios sem dados ficam de fora. Com poucos critérios, a estimativa é menos comparável ao F-Score completo.</p>':''}
 ${linhas.join('')}<small>Dados anuais. Para o ROA usa-se o resultado antes de itens extraordinários ou, por aproximação, o das operações continuadas ou o líquido. Emissões avaliadas pelos fluxos de financiamento. A solidez financeira não altera a decisão.</small>`;
 $('pontos17').showModal()
}
function abrirHist14(a){
 const grupo=a.pontos<=-3?'≤ −3':a.pontos<=2?'−2 a 2':a.pontos>=10?'≥ 10':String(a.pontos);
 const pc14=v=>num(v*100)+'%';
 const dados=ensaio14.filter(r=>r[1]===grupo);
 $('hCorpo').innerHTML=`<small>TESTE HISTÓRICO · VERSÃO 13</small><h2>${e(a.t)} · Análise técnica · ${estadoAcao(a)}/9</h2><p>Pontuação técnica original · <b>${a.pontos}</b>. A tabela mostra 0 abaixo de zero e 9 acima de nove. A decisão e o histórico usam a pontuação original.</p><p>Grupo ${grupo} · S&P 500, 400 e 600 · janeiro de 2022 a dezembro de 2026</p>
 <div style="overflow:auto"><table><thead><tr>${['Sessões','Sinais','Média','Mediana','Positivos','SPY','Queda máx. média'].map(k=>'<th>'+k+'</th>').join('')}</tr></thead><tbody>${dados.map(r=>'<tr>'+[r[0],r[2].toLocaleString('pt-PT'),...[3,4,5,6,9].map(i=>pc14(r[i]))].map(k=>'<td>'+k+'</td>').join('')+'</tr>').join('')}</tbody></table></div>
 <p>Resultados do grupo de pontuação técnica no conjunto das ações estudadas. Não são uma previsão para ${e(a.t)}. O consenso histórico dos analistas não foi incluído.</p>
 <small>Compra na abertura seguinte e saída no fecho do prazo indicado. Custo de 0,05% em cada operação. A queda mede a perda desde o pico de cada operação. Sinais sobrepostos e cobertura histórica incompleta (90,46%).</small>`;
 $('hist14').showModal()
}
function qualidade14(){
 const linhas=D.acoes.filter(a=>!a.externa),total=linhas.length;
 const cont=f=>linhas.filter(f).length;
 const pend=linhas.filter(a=>a.problema||a.alertaFX);
 const reg=linhas.filter(a=>a.serie);
 const metricas=[['Sinais válidos',reg.length],['Sem decisão',total-reg.length],['Cache de ações',cont(a=>a.cache75)],['Capitalização USD',cont(a=>a.capUSD>0)],['Consenso',cont(a=>a.media>0&&a.n>0)],['FR 3M',cont(a=>Number.isFinite(a.fr3))]];
 $('qTitulo').textContent='Qualidade dos dados · '+reg.length+' de '+total+' ações com sinal válido · '+linhas.filter(a=>a.parcial76).length+' parciais · '+(pend.length||D.avisos?.length?'Ver avisos':'Ver cobertura');
 $('qConteudo').innerHTML='<div class="grid14">'+metricas.map(([k,n])=>'<div><small>'+k+'</small><strong>'+n.toLocaleString('pt-PT')+'</strong></div>').join('')+'</div><p>Os sinais exigem pelo menos 210 sessões e indicadores válidos. Um fecho recuperado da cache só é aceite para a sessão de referência da bolsa. A data é indicada na tabela. Estes fechos não geram novos alertas. Fechos anteriores ficam excluídos. Um feriado local pode afetar a comparação. As contagens excluem pesquisas externas.</p>'+
 pend.map(a=>'<div><b>'+e(a.t)+'</b> · '+e(a.data)+' · '+e(a.problema||a.alertaFX)+'</div>').join('')+
 (D.avisos||[]).map(s=>'<p>'+e(s)+'</p>').join('')+
 '<small>Versão 83 · As estatísticas históricas são fixas. O arquivo local regista cada execução bem-sucedida.</small>';
}
qualidade14();

const ordem=['Compra forte','Compra','Manter','Venda','Sem dados'];
const prazos=['Ambos','Curto prazo','Médio prazo'];
function fracaoCompra(v){
 if(!Array.isArray(v)||v.length!==5||!v.every(n=>Number.isInteger(n)&&n>=0))return null;
 const total=v.reduce((s,n)=>s+n,0);
 return total?(v[0]+v[1])/total:null;
}
for(const a of D.acoes)a.apoio=fracaoCompra(a.votos);
const nivelPrazo=a=>prazos.indexOf(a.prazo)<0?3:prazos.indexOf(a.prazo);
const decrescente=(x,y)=>Number.isFinite(x)?(Number.isFinite(y)?y-x:-1):(Number.isFinite(y)?1:0);
const scoreRR=a=>Number.isFinite(a.rrReal)&&a.rrReal>0?a.rrReal:-1;
const scoreATR=a=>Number.isFinite(a.ajustado)?a.ajustado:-999;
const comparar=(a,b)=>ordem.indexOf(a.decisao)-ordem.indexOf(b.decisao)||
 decrescente(scoreRR(a),scoreRR(b))||decrescente(scoreATR(a),scoreATR(b))||
 nivelPrazo(a)-nivelPrazo(b)||decrescente(a.apoio,b.apoio)||a.t.localeCompare(b.t);
function apoioAnalistas(a){
 if(a.apoio==null)return '<b>—</b>';
 const v=a.votos;
 const texto=v[0]+' Compra forte + '+v[1]+' Compra';
 return '<b class="apoio" title="'+texto+'">'+a.apoio.toLocaleString('pt-PT',{style:'percent',maximumFractionDigits:2})+'</b>';
}
const num=x=>x==null?'—':x.toLocaleString('pt-PT',{minimumFractionDigits:2,maximumFractionDigits:2});
const pct=x=>x==null?'—':`<b class="${x<0?'n':'p'}">${x>0?'+':''}${num(x)}%</b>`;
const lista=D.acoes.filter(a=>a.lista);

let modo;

const anteriores=new Map();
for(const s of D.setores){
 const grupo=D.rankingAnterior.filter(a=>a.setor===s.nome);
 for(const a of grupo)a.apoio=fracaoCompra(a.votos);
 grupo.sort(comparar).forEach((a,i)=>{
  if(a.data===D.dataAnterior)anteriores.set(a.t,{setor:s.nome,pos:i+1});
 });
}
function posicao(a){
 if(!a.pos)return '—';
 const ant=anteriores.get(a.t);
 if(!ant||ant.setor!==a.setor||a.data!==D.sessao)return a.pos+'<small title="Sem posição comparável na sessão anterior">—</small>';
 const saldo=ant.pos-a.pos;
 const texto=saldo>0?'Subiu':saldo<0?'Desceu':'Manteve';
 const descricao=texto+' · '+ant.pos+'º → '+a.pos+'º';
 return `<b>${a.pos}</b><small class="mudanca ${saldo>0?'subiu':saldo<0?'desceu':'igual'}" title="${e(descricao)}" aria-label="${e(descricao)}">${saldo>0?'↑ '+saldo:saldo<0?'↓ '+(-saldo):'='}</small>`;
}
function selecionarSetor(grupo){
 const escolhidas=new Set(grupo.filter(a=>a.decisao==='Compra forte'||a.decisao==='Compra').slice(0,10));
 grupo.forEach((a,j)=>{a.pos=a.serie?j+1:null;a.selecionada=a.lista||escolhidas.has(a)});
}
$('referencia').textContent=anteriores.size?'Posição no setor face à sessão anterior':'Sem classificação publicada para a sessão anterior.';
D.setores.forEach((s,i)=>{
 const card=$('sec').children[i+2];card.onclick=()=>mostrar(s.nome);
 card.firstElementChild.textContent=setoresPT[s.nome];
 const sinais=card.querySelector('.sinais');
 if(sinais)sinais.insertAdjacentHTML('beforeend',' · ★ '+lista.filter(a=>a.setor===s.nome).length);
 const grupo=D.acoes.filter(a=>a.setor===s.nome).sort(comparar);
 selecionarSetor(grupo);
 const seq=new Map();
 for(const a of grupo)if(a.serie&&a.capGrupo){
   a.posCap=(seq.get(a.capGrupo)||0)+1;seq.set(a.capGrupo,a.posCap)
 }
});
const ambienteWatch=D.demo?'demo':'real';
const chave='sp500.watch.v2.'+ambienteWatch;
const iniciais=D.watch80;
const migracao80='sp500.watch.inicial80.'+ambienteWatch;
let watch=new Set(iniciais);
const avisoLocal=()=>{$('memoria').textContent='Armazenamento indisponível. As alterações só se mantêm enquanto esta página estiver aberta.'};
try{
 const atual=localStorage.getItem(chave);
 const guardada=JSON.parse(atual??localStorage.getItem('sp500.watch.v1.'+ambienteWatch)??JSON.stringify(iniciais));
 if(Array.isArray(guardada)){
  const validas=guardada.filter(t=>typeof t==='string'&&t.length);
  const primeira80=localStorage.getItem(migracao80)!=='1';
  watch=new Set(primeira80?[...iniciais,...validas]:validas);
  if(primeira80||atual===null){
   localStorage.setItem(chave,JSON.stringify([...watch]));
   localStorage.setItem(migracao80,'1')
  }
 }
}catch{avisoLocal()}
const chave79='sp500.minhas.v1.'+ambienteWatch;
const carteira82=['NVDA','MU','IMMR','TSM'];
const minhas79=new Set(carteira82);
try{
 const marca82='sp500.minhas.inicial82.'+ambienteWatch;
 const anterior=localStorage.getItem(chave79);
 const guardadas=JSON.parse(anterior||'[]');
 if(Array.isArray(guardadas)){
  const inicial=anterior===null||localStorage.getItem(marca82)!=='1';
  if(!inicial)minhas79.clear();
  for(const t of guardadas)if(typeof t==='string'&&t)minhas79.add(t);
  if(inicial){
   localStorage.setItem(chave79,JSON.stringify([...minhas79]));
   localStorage.setItem(marca82,'1')
  }
 }
}catch{avisoLocal()}
function listaPessoal79(id){return id==='watch'?watch:id==='minhas79'?minhas79:null}
function contador(){
 cartao79('watch','Watch List',watch);
 cartao79('minhas79','Minhas ações',minhas79)
}
function cartao79(id,nome,conjunto){
 const grupo=D.acoes.filter(a=>conjunto.has(a.t));
 const ano=(D.sessao||D.data||'').slice(0,4);
 const val=grupo.filter(a=>Number.isFinite(a.ytd)&&a.data?.startsWith(ano));
 const media=val.length?val.reduce((x,a)=>x+a.ytd,0)/val.length:null;
 const dif=media!=null&&Number.isFinite(D.sp)?media-D.sp:null;
 const total=dec=>grupo.filter(a=>a.decisao===dec).length;
 const acima=media==null?'Sem retornos comparáveis':val.filter(a=>a.ytd>media).length+' acima da média';
 $(id).innerHTML=`<b>${nome} · ${grupo.length}</b><br>Média YTD · ${fmtYtd(media)}<br>S&amp;P 500 (SPY) YTD · ${fmtYtd(D.sp)}<br>Diferença · ${fmtYtd(dif,' p.p.')}<br>${acima}<br><b>Compra forte · ${total('Compra forte')}</b><br>Compra · ${total('Compra')}<small>YTD disponível · ${val.length}/${grupo.length}${conjunto.size>grupo.length?' · '+(conjunto.size-grupo.length)+' fora da análise':''}</small>`
}
function marcarMinha79(t,ativo){
 if(ativo)minhas79.add(t);else minhas79.delete(t);
 try{localStorage.setItem(chave79,JSON.stringify([...minhas79]))}catch{avisoLocal()}
 salvarExterna(D.acoes.find(a=>a.t===t));
 contador();
 if(modo==='minhas79'&&!$('pesquisaAcoes77').value.trim())render()
}
function botaoMinha79(r,t){
 const b=document.createElement('button');
 b.type='button';b.className='minha79';
 function pintar(){
  const ativa=minhas79.has(t);
  b.textContent=ativa?'✓ Minhas ações':'+ Minhas ações';
  b.title=ativa?'Remover '+t+' de Minhas ações':'Adicionar '+t+' a Minhas ações';
  b.setAttribute('aria-label',b.title);
  b.setAttribute('aria-pressed',String(ativa))
 }
 b.onclick=ev=>{ev.stopPropagation();marcarMinha79(t,!minhas79.has(t));pintar()};
 pintar();r.cells[2].append(b)
}
$('minhas79').onclick=()=>mostrar('minhas79');
function marcar(t,ativo){
 if(ativo)watch.add(t);else watch.delete(t);
 salvarExterna(D.acoes.find(a=>a.t===t));
 try{localStorage.setItem(chave,JSON.stringify([...watch]))}catch{avisoLocal()}
 atualizarAvisos(t);contador();
 if(modo==='watch'&&!$('pesquisaAcoes77').value.trim())render();
}
$('watch').onclick=()=>mostrar('watch');
function variacao(x){
 return x==null?'—':(x>0?'+':'')+num(100*x)+'%';
}
function etiqueta(a){
 const f=a.fin;
 return `<button class="saude ${f.riscos.length?'risco':f.estado==='Lucro e crescimento'?'bom':''}" aria-label="Análise financeira de ${e(a.t)}">${e(f.estado)}<small>Receitas ${variacao(f.vendas)}${f.riscos.length?' · '+f.riscos.length+(f.riscos.length===1?' alerta':' alertas'):''}</small></button>`;
}
const verificar={
 'Information Technology':'Dependência de grandes clientes, obsolescência e custos de desenvolvimento.',
 'Financials':'Exposição ao risco de crédito, liquidez, regulação e sensibilidade às taxas de juro.',
 'Industrials':'Ciclo de encomendas, custos de produção e utilização da capacidade instalada.',
 'Health Care':'Patentes, ensaios clínicos e decisões dos reguladores.',
 'Energy':'Preços da energia, custos de extração e necessidades de investimento.',
 'Real Estate':'Taxa de ocupação, refinanciamento e fundos gerados pelas operações (FFO).',
 'Consumer Staples':'Pressão sobre margens, poder de negociação e custos de distribuição.',
 'Consumer Discretionary':'Confiança dos consumidores, procura e gestão de inventários.',
 'Communication Services':'Concorrência, regulação, retenção de clientes e evolução das receitas.',
 'Utilities':'Tarifas reguladas, financiamento de infraestruturas e preço da energia.',
 'Materials':'Preço das matérias-primas, procura industrial e custos energéticos.'
};
function negocio(a,url){
 const f=a.fin;
 const curto=a.negocio||(f.perfil&&f.perfil.length>320?f.perfil.slice(0,320).replace(/ [^ ]*$/,'')+'…':f.perfil);
 let html='<h3>O que faz a empresa</h3><p>'+e(curto||'Descrição indisponível.')+'</p>';
 if(f.perfil&&curto!==f.perfil&&!D.demo)html+='<details><summary>Perfil original do fornecedor</summary><p lang="en">'+e(f.perfil)+'</p></details>';
 html+='<h3>Notícias recentes</h3>';
 if(D.demo)return html+'<p>Exemplo fictício · Na versão com dados reais, esta área apresenta até três notícias dos últimos sete dias, com data, fonte e ligação.</p>';
 html+='<small>Últimos 7 dias à data da recolha</small>';
 if(a.noticias?.length)html+=a.noticias.map(n=>`<p><a target="_blank" rel="noopener noreferrer" href="${e(n.url)}">${e(n.titulo)}</a><small>${e(n.fonte)} · ${e(n.data)}</small></p>`).join('');
 else html+=a.noticias?'<p>Sem artigos recentes devolvidos pelo fornecedor.</p>':'<p>Não foi possível obter notícias nesta atualização.</p>';
 return html+'<a target="_blank" rel="noopener noreferrer" href="'+url+'news/">Consultar notícias no Yahoo Finance ↗</a>';
}
function ficha(a){
 const f=a.fin, t=encodeURIComponent(a.t), url='https://finance.yahoo.com/quote/'+t+'/';
 const valor=x=>x==null?'—':num(x/1e6)+' M '+e(f.moeda||'(moeda não indicada)');
 const ponto=(k,v)=>`<div><dt>${k}</dt><dd>${v}</dd></div>`;
 const leitura=[];
 if(f.margem!=null)leitura.push('Por cada 100 unidades de receita, a empresa registou '+num(Math.abs(f.margem)*100)+' de '+(f.margem<0?'prejuízo':'resultado líquido atribuível aos acionistas ordinários')+'.');
 if(f.vendas!=null&&f.resultados!=null){
  if(f.vendas>0&&f.resultados<0)leitura.push('As receitas subiram e os resultados recuaram. Verifica os custos, os juros e os efeitos extraordinários.');
  else if(f.vendas>0&&f.resultados>0)leitura.push('As receitas e os resultados trimestrais cresceram face ao mesmo período do ano anterior.');
 }
 if(!f.especial&&f.lucro>0&&f.caixa!=null)leitura.push(f.caixa>0?'A atividade operacional também gerou caixa.':'O lucro contabilístico não foi acompanhado por geração positiva de caixa operacional.');
 $('corpo').innerHTML=`<small>${D.demo?'DEMONSTRAÇÃO · DADOS FICTÍCIOS':'Yahoo Finance'} · ${e(a.t)}</small>
 <h2>${e(a.nome)}</h2><p>${e(setoresPT[a.setor])} · ${e(f.atividade||'Atividade não indicada')}</p>
 ${negocio(a,url)}
 <h3>${e(f.estado)}</h3><p>${leitura.join(' ')||'Informação insuficiente para uma avaliação conjunta.'}</p>
 <h3>Dimensão e negociação</h3><dl>${ponto('Capitalização',capital(a,true))}${ponto('Volume diário',volumeDiario(a,true))}${ponto('Volume médio · 20 sessões',liquidez(a))}${ponto('ATR 14 em %',num(a.atrPct))}${ponto('Potencial em ATR',num(a.ajustado))}</dl>
 <h3>Resultados dos últimos 12 meses</h3><dl>
 ${ponto('Receitas',valor(f.receita))}${ponto('Resultado líquido¹',valor(f.lucro))}${ponto('Margem¹',variacao(f.margem))}${ponto('Fluxo de caixa operacional',valor(f.caixa))}</dl>
 <small>¹ Parcela atribuível aos acionistas ordinários. M = milhões.</small>
 <h3>Último trimestre disponível · ${e(f.trimestre)}</h3><dl>
 ${ponto('Receitas · variação homóloga',variacao(f.vendas))}${ponto('Resultados · variação homóloga',variacao(f.resultados))}
 ${f.especial?'':ponto('Dívida / capital próprio',f.divida==null?'—':num(f.divida)+'%')+ponto('Liquidez corrente',num(f.liquidez))}</dl>
 <h3>Riscos financeiros</h3>${f.riscos.length?'<ul class=n>'+f.riscos.map(x=>'<li>'+e(x)+'</li>').join('')+'</ul>':'<p>Sem alertas nos dados disponíveis. Podem faltar indicadores relevantes.</p>'}
 <p><b>A verificar no setor</b> · ${e(verificar[a.setor])}</p>
 <details><summary>Critérios e limites</summary><p>A classificação combina o sinal do resultado anual móvel com a evolução trimestral homóloga das receitas e dos resultados. A variação pode ser pouco informativa quando a base é negativa. Os alertas assinalam prejuízo ou contração e, fora das finanças e do imobiliário, caixa operacional negativa, dívida superior a 200% do capital próprio ou rácio negativo e liquidez inferior a 1. Os limites são indicativos. Os campos em falta surgem com um travessão. Confirma os riscos e as datas nos relatórios da empresa. Esta leitura não inclui notícias em tempo real.</p></details>
 ${D.demo?'':`<p><a href="${url}profile/" target="_blank" rel="noopener">Perfil</a> · <a href="${url}financials/" target="_blank" rel="noopener">Demonstrações financeiras</a> · <a href="https://www.sec.gov/edgar/search/#/entityName=${t==='ASML.AS'?'ASML':t}" target="_blank" rel="noopener">Relatórios na SEC</a></p>`}`;
 $('ficha').showModal();$('ficha').scrollTop=0;
}
const coresVotos=['#16c59a','#a7c182','#f1cb54','#ff9351','#ff646c'];
const nomesVotos=['Compra forte','Compra','Manter','Venda','Venda forte'];

function barras(a){
 const pares=[a.anterior,a.votos],precos=[a.alvoAnterior,a.alvoA];
 const totais=pares.map(v=>v?v.reduce((s,n)=>s+n,0):0),max=Math.max(1,...totais);
 const meses=pares.map((v,j)=>{
  const total=totais[j],favor=total?v[0]+v[1]:0;
  const rotulo=total?favor+'/'+total:'—';
  const detalhe=D.meses[j]+' · Alvo médio '+num(precos[j])+' '+(a.moeda||'')+(!j&&a.dataAnterior?' em '+a.dataAnterior:'')+' · '+(total?nomesVotos.map((nome,i)=>nome+' '+v[i]).join(', ')+' · '+rotulo+' ('+num(100*favor/total)+'%)':'Sem recomendações');
  const graf=total?v.map((n,i)=>'<i style="height:'+100*n/total+'%;background:'+coresVotos[i]+'"></i>').join(''):'';
  return `<span class="mesA" title="${e(detalhe)}" aria-label="${e(detalhe)}">${e(D.meses[j])}<span class="grafA"><span class="barraA" style="height:${total*100/max}%">${graf}</span></span><span class="votosA">${rotulo}</span></span>`
 }).join('');
 return `<div class="analiseVotos mensal" role="button" tabindex="0" aria-label="Recomendações e empresa ${e(a.t)}">${meses}<span class="rodapeA">${a.apoio==null?'Sem votos atuais':num(a.apoio*100)+'% · '+consenso(a)}</span></div>`
}
function consenso(a){
 const v=a.votos;
 if(!Array.isArray(v)||v.length!==5||!v.every(n=>Number.isInteger(n)&&n>=0)||!v.some(Boolean))return 'Sem dados';
 const maximo=Math.max(...v);
 const lideres=['Compra forte','Compra','Manter','Venda','Venda forte'].filter((_,i)=>v[i]===maximo);
 return lideres.map(nome=>'<b>'+nome+'</b>').join('<br>');
}
const prazos15={d1:'1 dia',s1:'1 semana',m1:'1 mês',m3:'3 meses',m6:'6 meses',a1:'1 ano',ytd:'YTD',a3:'3 anos',a5:'5 anos',a10:'10 anos'};
const chaves15=Object.keys(prazos15);
let periodo15='ytd';
const rot15=()=>prazos15[periodo15];
function valor15(a,k=periodo15){
 return a.ret15?.[k]?.[0]??(k==='ytd'&&!a.ret15?a.ytd:null)
}
function seletor15(){
 return '<select title="Escolhe o período para calcular o retorno de todas as ações." id="periodo15" aria-label="Período da rentabilidade">'+chaves15.map(k=>'<option value="'+k+'" '+(k===periodo15?'selected':'')+'>'+prazos15[k]+'</option>').join('')+'</select>'
}
function cel15(a){
 const valor=valor15(a);
 return '<button type="button" class="abrir15" title="Comparar os dez períodos" aria-label="'+e(a.t)+' · Rentabilidade · '+rot15()+'">'+pct(valor)+'</button>'
}
function abrir15(a){
 const linhas=chaves15.map(k=>[k,...(a.ret15?.[k]||[valor15(a,k),null,null,null,null])]);
 const fmt=d=>d?d.split('-').reverse().join('/'):'—';
 const moeda=e(a.moeda||'—');
 const cab=['Período','Ação','SPY','Setor','Δ SPY (p.p.)','CAGR','Base'];
 $('conteudo15').innerHTML=`<form method="dialog"><button style="float:right">Fechar ×</button></form>
 <small>${D.demo?'DEMONSTRAÇÃO · ':''}RENTABILIDADE · ${fmt(a.data)}</small><h2 id="titulo15">${e(a.t)} · ${e(a.nome)}</h2>
 <div class="comparar15"><div class="box15"><table><thead><tr>${cab.map(x=>'<th>'+x+'</th>').join('')}</tr></thead><tbody>${linhas.map(([k,v,b,s,c,d])=>`<tr class="${k===periodo15?'ativa15':''}"><td><button type="button" class="prazo15" data-k="${k}">${prazos15[k]}</button></td><td>${pct(v)}</td><td>${pct(b)}</td><td>${pct(s)}</td><td>${pp14(v==null||b==null?null:v-b)}</td><td>${pct(c)}</td><td>${fmt(d)}</td></tr>`).join('')}</tbody></table></div>
 <div class="perfil15"><b>Comparar retornos</b><small>Escolhe um período na tabela.</small><div id="barras15" aria-live="polite"></div></div></div>
 <p>Fechos ajustados · Ação em ${moeda} · SPY e ETF setorial ${e(a.etf15||'—')} em USD. Comparação em moedas locais, sem conversão cambial. A diferença face ao SPY é expressa em pontos percentuais.</p>
 <small>1 dia usa o fecho anterior. Nos outros prazos usa-se a última sessão até à data de referência. YTD parte do último fecho do ano anterior. CAGR é a taxa anual composta para prazos de um ano ou mais. O traço indica que não há dados comparáveis ou que o cálculo não se aplica.</small>
 ${a.problema?'<p class=n>'+e(a.problema)+'</p>':''}${a.externa&&!a.ret15?'<p>Atualiza esta pesquisa externa para obter o histórico.</p>':''}`;
 function barras(k){
  const [,v,b,s]=linhas.find(z=>z[0]===k);
  const dados=[[a.t,v,'#08796b'],['SPY',b,'#326895'],[a.etf15||'Setor',s,'#9c6219']];
  const max=Math.max(.01,...dados.map(z=>Math.abs(z[1]??0)));
  $('barras15').innerHTML='<h3>'+prazos15[k]+'</h3>'+dados.map(([nome,z,cor])=>{
    const w=Math.abs(z??0)/max*50;
    return `<div class="par15"><b>${e(nome)}</b><span>${pct(z)}</span></div><div class="eixo15"><i style="background:${cor};left:${z<0?50-w:50}%;width:${w}%"></i></div>`
  }).join('')+'<small>Zero ao centro · escala comum às três barras</small>';
  for(const bt of $('conteudo15').querySelectorAll('.prazo15')){
   bt.closest('tr').classList.toggle('ativa15',bt.dataset.k===k);
   bt.setAttribute('aria-pressed',String(bt.dataset.k===k))
  }
 }
 for(const bt of $('conteudo15').querySelectorAll('.prazo15'))bt.onclick=()=>barras(bt.dataset.k);
 barras(periodo15);
 $('rent15').showModal()
}

const colunas=[
 // Identificação & Ranking
 ['pos','# setor','num'],['t','Ação','texto'],['setor','Setor','cat'],['capGrupo','Capitalização','cat'],
 // Sinal & Horizonte
 ['decisao','Decisão','cat'],['prazo','Prazo','cat'],['pontos','Análise técnica (0–9)','num'],['fscore','Solidez financeira (0–9)','num'],['tendencia','Tendência','cat'],['formacao','Formação','cat'],
 // Preço, Alvo & Avaliação
 ['max52','Máx. / Mín. 52 sem.','num'],['preco','Preço','num'],['alvo','Preço alvo','num'],['potencial','Potencial de lucro (%)','num'],['avaliacao','Avaliação','cat'],['rr','G/R','num'],
 // Risco & Liquidez
 ['atrPct','ATR 14 (%)','num'],['ajustado','Potencial em ATR','num'],['vol20','Volume médio (20 sessões)','num'],['volume','Volume diário','num'],['varVol','Δ vol. (%)','num'],
 // Fundamentos & Consenso
 ['fin','Situação financeira','cat'],['apoio','Analistas','num'],
 // Performance Relativa
 ['fr3','FR 3M (p.p.)','num'],['rent','Rentabilidade selecionada (%)','num'],...chaves15.map(k=>[k==='ytd'?k:'ret_'+k,'Rentabilidade '+prazos15[k]+' (%)','num']),['supera','Supera setor YTD','cat']];
const config=new Map(colunas.map(c=>[c[0],c]));
const chaveVista='sp500.vista.v2.'+(D.demo?'demo':'real');
let criterios=[],condicoes=[],minimoGR=0;
try{
 const v=JSON.parse(localStorage.getItem(chaveVista)||'{}');
 if([1.5,2].includes(v.minimoGR)||(v.minimoGR===1&&v.grEscolhido===true))minimoGR=v.minimoGR;
 if(Array.isArray(v.criterios))criterios=v.criterios.filter(o=>o&&config.has(o.k)&&[1,-1].includes(o.d));
 if(Array.isArray(v.condicoes))condicoes=v.condicoes.filter(o=>o&&config.has(o.k)&&typeof o.de==='string'&&typeof o.ate==='string');
}catch{avisoLocal()}
function guardarVista(){
 try{localStorage.setItem(chaveVista,JSON.stringify({criterios,condicoes,minimoGR,grEscolhido:true}))}catch{avisoLocal()}
}
function estadoAcao(a){
 return a.serie&&Number.isFinite(a.pontos)?Math.min(9,Math.max(0,a.pontos)):null
}
function campo(a,k){
 if(k==='formacao')return nome27(a);
 if(k==='pontos')return estadoAcao(a);
 if(k==='rent')return valor15(a);
 if(k==='ytd')return valor15(a,'ytd');
 if(k.startsWith('ret_'))return valor15(a,k.slice(4));
 if(k==='fin')return a.fin?.estado;
 if(k==='setor')return setoresPT[a.setor];
 if(k==='supera')return a.supera==null?null:a.supera?'Sim':'Não';
 if(k==='apoio')return a.apoio==null?null:100*a.apoio;
 return a[k];
}
const alfabetica=new Intl.Collator('pt-PT',{numeric:true,sensitivity:'base'});
function valorOrdenado(a,k){
 if(k==='decisao')return a.decisao==='Sem dados'?null:4-ordem.indexOf(a.decisao);
 if(k==='prazo')return a.prazo?3-nivelPrazo(a):null;
 if(k==='capGrupo')return a.capGrupo?5-caps.indexOf(a.capGrupo):null;
 if(k==='avaliacao')return {'Subvalorizada':3,'Valor justo':2,'Sobrevalorizada':1}[a.avaliacao]??null;
 return campo(a,k)
}
function compararVista(a,b){
 for(const {k,d} of criterios){
  const x=valorOrdenado(a,k),y=valorOrdenado(b,k);
  if(x==null&&y==null)continue;
  if(x==null||y==null)return x==null?1:-1;
  const delta=typeof x==='string'?alfabetica.compare(x,y):x-y;
  if(delta)return d*delta;
 }
 return comparar(a,b)
}
function ordenarPor(k){
 const atual=criterios.find(c=>c.k===k);
 if(atual)atual.d*=-1;
 else criterios.push({k,d:['decisao','prazo','capGrupo'].includes(k)||(config.get(k)[2]==='num'&&k!=='pos')?-1:1});
 guardarVista();render();
}
const dicasColuna={
 pos:'Posição da ação no setor e mudança face à sessão anterior.',
 t:'Símbolo da ação e setor da empresa. A estrela identifica a lista fixa.',
 decisao:'Sinal técnico da ação, desde Compra forte até Venda.',
 prazo:'Horizonte estimado do sinal de compra.',
 pontos:'Análise técnica de 0 a 9. Clica na pontuação para ver o que contribuiu e o que falta.',
 fscore:'Solidez financeira pelo Piotroski F-Score de 0 a 9. O asterisco indica uma estimativa com dados parciais.',
 tendencia:'Direção do preço face às médias móveis de 50 e 200 sessões.',
 formacao:'Maior alvo ativo entre 1M, 3M e 6M. O botão + permite comparar outros alvos. A pontuação usa 120 sessões.',
 apoio:'Votos de Compra forte + Compra sobre o total (x/y). Passa o cursor sobre as barras para ver os preços-alvo. Ordenação pela percentagem atual. O preço anterior é o último registado nesse mês. — indica dados indisponíveis.',
 rr:'Ganho até ao alvo dividido pela perda até ao stop técnico. Se for 2, o ganho potencial é o dobro da perda estimada.',
 potencial:'Retorno para cada alvo = (alvo ÷ preço atual − 1) × 100. A ordenação e o filtro usam o potencial técnico.',
 capGrupo:'Valor de mercado da empresa em dólares e categoria de dimensão.',
 max52:'Máximo em cima e mínimo em baixo. Preços intradiários ajustados das últimas 252 sessões. Ordenação e filtro pelo máximo. — indica dados insuficientes.',
 preco:'Último preço de fecho disponível na moeda de cotação.',
 alvo:'Maior alvo técnico ativo de 1M, 3M ou 6M e, abaixo, alvo médio dos analistas, na moeda da ação. Sem alvo, mostra a direção da formação. Sem formação, mostra a tendência de Alta ou Baixa, ou --. A ordenação e o filtro usam apenas o alvo técnico numérico.',
 fin:'Resumo dos indicadores financeiros da empresa e dos alertas identificados.',
 avaliacao:'Compara o alvo médio dos analistas com o preço atual. Os limites de classificação são +15% e −15%.',
 atrPct:'Volatilidade das últimas 14 sessões. Mede a amplitude média das oscilações em percentagem do preço, incluindo saltos entre sessões.',
 ajustado:'Número de oscilações médias (ATR) entre o preço atual e o alvo técnico.',
 volume:'Número de ações negociadas na sessão indicada.',
 varVol:'Variação percentual do volume face à média das 10 sessões anteriores.',
 fr3:'Retorno da ação em 3 meses menos o do ETF SPY, que acompanha o S&P 500. Um valor de +5 indica vantagem de 5 pontos percentuais.',
 rent:'Retorno da ação no período selecionado. Clica no valor para comparar os prazos.',
 supera:'Indica se a ação superou o ETF do seu setor desde o início do ano.'
};
function padrao27(a){
 const lista=(a.janelas27||[]).filter(x=>[1,3,6].includes(x.m));

 let melhor=null;
 for(const f of lista){
  if(![1,3,6].includes(f.m)||!Number.isFinite(f.alvo)||f.alvo<=0)continue;
  if(!melhor||f.alvo>melhor.alvo||(f.alvo===melhor.alvo&&f.m>melhor.m))melhor=f
 }
 return melhor||lista.find(x=>Math.abs(x.s)===1&&x.alvo==null)||lista.find(x=>x.s===0&&x.alvo==null)||lista.find(x=>x.alvo==null)
}
function nome27(a){
 return padrao27(a)?.nome||a.formacao
}
function direcao71(formacoes){
 const sinais=new Set(formacoes.map(f=>f.s));
 if(sinais.has(1)&&sinais.has(-1))return '↕ Mista';
 if(sinais.has(1))return '<span class="p">↑ Altista</span>';
 if(sinais.has(-1))return '<span class="n">↓ Baixista</span>';
 return sinais.has(0)?'Indefinida':'--'
}
function semAlvo71(f){
 return f?.s==null?'--':direcao71([f])+' · Sem alvo ativo'
}
function alternativas27(a){
 return (a.janelas27||[]).filter(x=>x.s!=null).length>1
}
function mais27(a){
 return alternativas27(a)?'<button type="button" class="mais27" aria-label="Comparar as formações de '+e(a.t)+'" title="Ver todas as formações e alvos">+</button>':''
}
function celula27(a){
 const f=padrao27(a);
 if(!f)return e(a.formacao);
 return e(f.nome)+(f.linhas.length?'<small><b>'+f.m+'M</b> '+mais27(a)+'</small>':'')
}
function resumoAlvo27(a){
 const f=padrao27(a);
 if(f?.alvo==null){
  if(f?.s==null)return '';
  const formas=(a.janelas27||[]).filter(x=>x.s!=null);
  if(formas.some(x=>x.s===1)&&formas.some(x=>x.s===-1)){
   return '<span class="alvo27"><b>'+formas.filter(x=>x.s).map(x=>e(x.nome)+' · '+x.m+'M').join('<br>')+'</b> '+mais27(a)+'</span>'
  }
 }
 return '<span class="alvo27"><b>'+e(f.nome)+' · '+f.m+'M</b> '+mais27(a)+(f.estado73&&f.alvo==null?'<small>'+e(f.estado73)+'</small>':'')+'</span>'
}
function leitura74(f){
 if(!f.pausa74)return '';
 const mov=(f.mov74>0?'+':'')+num(f.mov74)+'%';
 const fase=f.nivel74==null?'À espera de rutura':('Nível rompido '+num(f.nivel74)+' · Volume '+num(f.volume74)+'× a média da pausa');
 return '<small>Mastro '+mov+' · Pausa de '+f.pausa74+' sessões · '+fase+'</small>'
}
function comparar27(a){
 const lista=a.janelas27||[];
 const op=$('opcoes27');
 op.innerHTML='<h2>'+e(a.t)+' · Formações e alvos</h2><p>Fecho de '+e(a.data)+' · '+num(a.preco)+' '+e(a.moeda)+'</p>'+
 [1,3,6].map(m=>'<h3>'+m+'M</h3>'+lista.map((x,i)=>x.m!==m?'':`<div class="item27"><div><b>${e(x.nome)}</b>${x.estado73?'<small>'+e(x.estado73)+'</small>':''}${leitura74(x)}${x.alvo!=null&&x.alvo===a.alvo?'<small>Maior alvo</small>':''}</div><div>${x.alvo==null?(semAlvo71(x)):'<b>'+num(x.alvo)+' '+e(a.moeda)+'</b><br>'+pct(100*(x.alvo/a.preco-1))}</div><button data-form="${i}">Ver gráfico</button></div>`).join('')).join('')+
 '<p>O maior alvo é a projeção mais alta. A probabilidade de atingir esse preço não foi estimada. A pontuação mantém a regra de 120 sessões.</p>';
 for(const b of op.querySelectorAll('button'))b.onclick=()=>{
  $('comparar27').close();a.escolha27=+b.dataset.form;detalhe(a.t)
 };
 $('comparar27').showModal()
}
function indicador27(a,meses,selecao){
 const m=[1,3,6].includes(meses)?meses:6;
 const lista=a.janelas27||[];
 const grupo=lista.filter(x=>x.m===m);
 const f=grupo.includes(lista[selecao])?lista[selecao]:grupo[0];
 const box=$('formGraf27');
 if(!f){box.textContent='Sem análise para este período.';return {linhas:[],alvo:null}}
 const titulo=meses===m?m+'M':'Últimos 6M';
 box.innerHTML='<strong>'+titulo+' · '+e(f.nome)+'</strong>'+(f.estado73?'<small>'+e(f.estado73)+'</small>':'')+'<span>'+(f.alvo!=null?'Alvo '+num(f.alvo)+' '+e(a.moeda)+' · '+pct((f.alvo/a.preco-1)*100):semAlvo71(f))+'</span>'+leitura74(f)+
 (grupo.length>1?'<select aria-label="Formação nesta janela" id="escolher27">'+grupo.map(x=>'<option value="'+lista.indexOf(x)+'" '+(x===f?'selected':'')+'>'+e(x.nome)+'</option>').join('')+'</select>':'')+
 '<button id="ver27">Comparar 1M · 3M · 6M</button>';
 $('ver27').onclick=()=>comparar27(a);
 return f
}
function tendencia72(a){
 if(a.tendencia==='Alta')return '<span class="p">↑ Alta</span>';
 if(a.tendencia==='Baixa')return '<span class="n">↓ Baixa</span>';
 return '--'
}
function semProjecao72(a){
 return (a.janelas27||[]).some(x=>x.s!=null)?direcao71(a.janelas27):tendencia72(a)
}
function parAlvos(a,percentagem){
 const f=padrao27(a);
 const mostrar=alvo=>{
  if(!Number.isFinite(alvo)||alvo<=0)return '--';
  if(!percentagem)return num(alvo);
  return Number.isFinite(a.preco)&&a.preco>0?pct(100*(alvo/a.preco-1)):'--'
 };
 const semAlvo=f?.alvo==null;
 const tecnico=semAlvo&&!percentagem?semProjecao72(a):mostrar(f?.alvo);
 const origem=!semAlvo?f.nome+' · '+f.m+'M':f?.s!=null?'Direção da formação sem preço alvo ativo. A projeção pode já ter sido atingida.':'Sem formação. A tendência usa as médias de 50 e 200 sessões. Sem preço alvo técnico.';
 return '<div class="parAlvos"><div title="'+e(origem)+'"><small>'+(semAlvo&&f?.s==null&&!percentagem?'Tendência':'Técnico')+'</small><strong>'+tecnico+'</strong>'+(percentagem?'':resumoAlvo27(a))+'</div><div title="Preço-alvo médio dos analistas"><small>Analistas</small>'+mostrar(a.alvoA)+'</div></div>'
}
function cabecalhos(){
 const botao=k=>{
  const i=criterios.findIndex(o=>o.k===k);
  const nome=k==='rent'?'Rentabilidade (%)':k==='capGrupo'?'Cap.':config.get(k)[1].replace('0–9','0‑9');
  if(k==='pos')return '<button type="button" class="ordenar" data-chave="pos" title="'+dicasColuna.pos+'"># setor <strong>Δ diário</strong></button>';
  const seta=i<0?'↕':(criterios[i].d===1?'↑':'↓')+(i+1);
  return `<button type="button" class="ordenar" data-chave="${k}" title="${e(dicasColuna[k])}">${nome} <b>${seta}</b></button>`
 };
 return ['pos','t','decisao','pontos','fscore','tendencia','apoio','rr','capGrupo','max52','preco','rent','alvo','potencial','fin','avaliacao','atrPct','ajustado','volume','fr3','supera'].map(k=>'<th title="'+e(dicasColuna[k])+'">'+botao(k)+(k==='rent'?seletor15():k==='decisao'?'<br>'+botao('prazo'):k==='apoio'?'<small>Compra + Compra forte</small>':k==='volume'?'<br>'+botao('varVol')+'<small title="Variação do volume face à média das 10 sessões anteriores.">vs. 10 sessões</small>':'')+'</th>').join('')
}
function cumpre(a){
 return condicoes.every(({k,de,ate})=>{
  const x=campo(a,k),tipo=config.get(k)[2];
  if(k==='decisao'&&de==='Compra ou Compra forte')return ['Compra','Compra forte'].includes(x);
  if(tipo==='cat')return (x??'Sem dados')===de;
  if(tipo==='texto')return (a.t+' '+a.nome).toLowerCase().includes(de.toLowerCase());
  return Number.isFinite(x)&&(!de||x>=Number(de))&&(!ate||x<=Number(ate))
 })
}
function pintarCriterios(){
 $('prioridades').innerHTML=criterios.length?criterios.map(({k,d},i)=>`<button data-retirar="${i}" title="Retirar este critério">${i+1}. ${config.get(k)[1]} ${d===1?'↑':'↓'} ×</button>`).join(''):'Ordem inicial · Decisão → G/R → Potencial em ATR → Prazo → Analistas';
 $('ativos').innerHTML=condicoes.map(({k,de,ate},i)=>`<button data-apagar="${i}">${config.get(k)[1]} · ${e(config.get(k)[2]==='num'?(de||'−∞')+' a '+(ate||'+∞'):de)} ×</button>`).join('');
 for(const b of $('prioridades').querySelectorAll('button'))b.onclick=()=>{criterios.splice(+b.dataset.retirar,1);guardarVista();render()};
 for(const b of $('ativos').querySelectorAll('button'))b.onclick=()=>{condicoes.splice(+b.dataset.apagar,1);guardarVista();editorFiltro();filtrar()};
}
$('campoFiltro').innerHTML=colunas.map(([k,n])=>`<option value="${k}">${n}</option>`).join('');
$('campoFiltro').value='decisao';
function editorFiltro(){
 const k=$('campoFiltro').value,tipo=config.get(k)[2];
 const opcoes=[...new Set(D.acoes.map(a=>campo(a,k)??'Sem dados'))].sort(alfabetica.compare);
 if(k==='decisao')opcoes.push('Compra ou Compra forte');
 $('valoresFiltro').innerHTML=tipo==='cat'?'<select id="de" aria-label="Valor"><option value="">Sem filtro</option>'+opcoes.map(x=>'<option>'+e(x)+'</option>').join('')+'</select>':
 tipo==='num'?'<input id="de" type="number" step="any" placeholder="Mínimo" aria-label="Mínimo"><input id="ate" type="number" step="any" placeholder="Máximo" aria-label="Máximo">':'<input id="de" placeholder="Nome ou símbolo" aria-label="Nome ou símbolo">';
 const f=condicoes.find(c=>c.k===k);
 if(f){$('de').value=f.de;if(tipo==='num')$('ate').value=f.ate}
 $('erroFiltro').textContent='';
}
$('campoFiltro').onchange=editorFiltro;editorFiltro();
$('valoresFiltro').oninput=()=>{
 const k=$('campoFiltro').value,numero=config.get(k)[2]==='num';
 const de=$('de').value.trim(),ate=numero?$('ate').value.trim():'';
 if((numero&&((de&&ate&&+de>+ate)||!$('de').checkValidity()||!$('ate').checkValidity()))){
  $('erroFiltro').textContent='Indica um valor ou um intervalo válido.';return;
 }
 $('erroFiltro').textContent='';
 condicoes=condicoes.filter(c=>c.k!==k);
 if(de||ate)condicoes.push({k,de,ate});
 guardarVista();filtrar()
};
$('resetOrdem').onclick=()=>{criterios=[];guardarVista();render()};
const caps=['Todas','Mega Cap','Large Cap','Mid Cap','Small Cap','Sem dados'];
const capsAtivas=new Set();let capManual=false,indiceManual=false;
const capAtiva=nome=>nome==='Todas'?capsAtivas.size===0:capsAtivas.has(nome);
const incluirCap=a=>(!capManual&&!a.capGrupo&&(a.parcial76||a.t==='ANT'))||!capsAtivas.size||capsAtivas.has(a.capGrupo||'Sem dados');
function alternarCap(nome){
 capManual=true;
 if(nome==='Todas')capsAtivas.clear();
 else if(capsAtivas.has(nome))capsAtivas.delete(nome);
 else capsAtivas.add(nome);
 if(capsAtivas.size===caps.length-1)capsAtivas.clear();
 filtrar()
}
function passaGR(a){
 const gr=a.rrReal??a.rr;
 return !minimoGR||(Number.isFinite(gr)&&(minimoGR===1?gr>1:gr>=minimoGR))
}
function passa(a,ignorarCap=false){
 if(!cumpre(a))return false;
 return (ignorarCap===true||incluirCap(a))&&
 passaGR(a)&&
 (!$('universo').value||$('universo').value==='todos'||$('universo').value.split('+').some(ix=>(a.indices||[String(a.origemIndice)]).includes(ix))||(!indiceManual&&(a.lista||$('pesquisaAcoes77').value.trim())))
}
function capital(a,detalhada=false){
 const nome=a.capGrupo;
 if(!nome)return detalhada?e(a.fonteCap):'<span title="'+e(a.fonteCap)+'">Sem dados</span>';
 if(!detalhada)return `<span title="Capitalização: ${num(a.capUSD/1e9)} mil milhões de USD · ${e(a.fonteCap)}" class="cap cat${caps.indexOf(nome)}">${nome}</span>`;
 return `<span class="cap cat${caps.indexOf(nome)}">${nome}</span><small>${num(a.capUSD/1e9)} mil M USD · ${e(a.fonteCap)}</small><small>${a.posCap?'N.º '+a.posCap+' no setor e dimensão':''}</small>`
}
function volumeDiario(a,detalhe=false){
 if(a.volume==null)return '—';
 const v=a.varVol;
 const formatar=x=>x.toLocaleString('pt-PT',{maximumFractionDigits:2});
 const sinal=v==null?'—':v===0?'= 0%':(v>0?'↑ +':'↓ −')+(Math.abs(v)<0.01?'&lt;0,01':formatar(Math.abs(v)))+'%';
 const classe=v>0?'subiu':v<0?'desceu':'igual';
 const ref='Volume de '+a.dataVol+' · Média das 10 sessões anteriores '+(a.baseVol!=null?formatar(a.baseVol):'indisponível');
 return '<span title="'+e(ref)+'">'+formatar(a.volume)+'<small class="mudanca '+classe+'">'+sinal+'</small></span>'+(detalhe?'<small>'+e(ref)+'</small>':'')
}
function liquidez(a){
 return a.vol20==null?'—':a.vol20.toLocaleString('pt-PT')+'<small>'+num(a.valor20/1e6)+' M '+a.moeda+'/dia</small>'
}
function filtrar(){
 if(!capManual){
  capsAtivas.clear();
  if(!listaPessoal79(modo))for(const c of ['Mega Cap','Large Cap','Mid Cap'])capsAtivas.add(c)
 }
 if(!indiceManual)$('universo').value=listaPessoal79(modo)?'todos':'msci+ftse100+600+nasdaq100';
 for(const b of $('caps').querySelectorAll('button'))b.setAttribute('aria-pressed',String(capAtiva(b.nomeCap)));
 for(const a of D.acoes)a.selecionada=false;
 D.setores.forEach((s,i)=>{
  const grupo=D.acoes.filter(a=>a.setor===s.nome&&passa(a)).sort(comparar);
  const compras=grupo.filter(a=>['Compra forte','Compra'].includes(a.decisao));
  for(const a of compras.slice(0,10))a.selecionada=true;
  for(const a of grupo)if(a.lista)a.selecionada=true;
  const card=$('sec').children[i+2];
  const conta=d=>grupo.filter(a=>a.decisao===d).length;
  const linha=card.querySelector('.sinais');
  if(linha)linha.innerHTML='<b>Compra forte · '+conta('Compra forte')+'</b><br>Compra · '+conta('Compra')+'　★ '+grupo.filter(a=>a.lista).length;
  const batem=card.querySelector('.batem');
  if(batem)batem.textContent=s.batem==null?'Comparação indisponível':grupo.filter(a=>a.supera).length+' ações superam o setor';
 });
 render();
}
for(const nome of caps){
 const botao=document.createElement('button');botao.nomeCap=nome;botao.textContent=nome;
 if(botao.setAttribute)botao.setAttribute('aria-pressed',String(capAtiva(nome)));
 botao.onclick=()=>alternarCap(nome);$('caps').appendChild(botao)
}
function sincronizarGR(){
 $('minGR1').checked=minimoGR===1;
 $('minGR').checked=minimoGR===2;
 $('minGR15').checked=minimoGR===1.5;
}
sincronizarGR();
for(const [id,valor] of [['minGR1',1],['minGR',2],['minGR15',1.5]]){
 $(id).onchange=()=>{minimoGR=$(id).checked?valor:0;sincronizarGR();guardarVista();filtrar()}
}
$('universo').value='msci+ftse100+600+nasdaq100';
$('universo').onchange=()=>{indiceManual=true;filtrar()};
$('limpar').onclick=()=>{
 sequencia++;
 $('resultadosYahoo').textContent='';
 $('pesquisaAcoes77').value='';
 criterios=[];
 condicoes=[];
 minimoGR=0;
 sincronizarGR();
 $('campoFiltro').value='decisao';
 editorFiltro();
 indiceManual=capManual=true;
 capsAtivas.clear();
 $('universo').value='todos';
 guardarVista();
 filtrar()
};
$('universo').hidden=false;
$('cobertura').textContent='Universo carregado · '+[...new Set(D.acoes.flatMap(a=>a.indices||[a.origemIndice]).filter(Boolean))].map(x=>({nasdaq100:'Nasdaq-100',ftse100:'FTSE 100',msci:'MSCI World (amostra)'}[x]||'S&P '+x)).join(', ')+' + lista fixa';
function mostrar(id){sequencia++;$('resultadosYahoo').textContent='';setorInteiro=false;modo=id;$('pesquisaAcoes77').value='';filtrar()}
let linhasCSV=[];
function csvTabela(linhas){
 const sim=x=>x?'Sim':'Não';
 const cab=['Watch List','Posição no setor','Variação diária da posição','Símbolo','Empresa','Lista fixa','Índice','Decisão','Prazo','Compra + Compra forte (%)','Opinião mais votada',
 ...D.meses.flatMap(m=>nomesVotos.map(n=>m+' · '+n)),
 'Potencial técnico (%)','Avaliação','Potencial dos analistas (%)','Alvo médio dos analistas','Capitalização','Ganho/risco','ATR 14 (%)','Potencial em ATR','Data do volume','Volume diário','Média das 10 sessões anteriores','Variação do volume (%)','Volume diário médio (20 sessões)','Montante médio diário (20 sessões)','Setor','Situação financeira','Receitas · variação homóloga (%)','Alertas financeiros','Análise técnica (0–9)','Solidez financeira (0–9)','Piotroski obtidos','Avaliados','Fim do exercício','Pontos técnicos originais','Preço','Moeda','Alvo','Origem do alvo','Formação','Janela','Formações e alvos','Formação da pontuação (120 sessões)','Tendência','YTD (%)','Supera setor','Capitalização (USD)','Fonte da capitalização','FR 1M (p.p.)','FR 3M (p.p.)','FR 6M (p.p.)','Data FR','ADX 14','Máximo 52 semanas','Mínimo 52 semanas','Distância ao máximo (%)','Sessão','Qualidade','Aviso cambial',...chaves15.filter(k=>k!=='ytd').map(k=>'Rentabilidade '+prazos15[k]+' (%)'),...['a1','a3','a5','a10'].map(k=>'CAGR '+prazos15[k]+' (%)')];
 function celula(x){
  if(x==null)return '';
  if(typeof x==='number')return Number.isFinite(x)?String(x).replace('.',','):'';
  let s=String(x).replaceAll(String.fromCharCode(13),' ').replaceAll(String.fromCharCode(10),' ');
  if(['=','+','-','@'].includes(s.trimStart()[0]))s="'"+s;
  return '"'+s.replaceAll('"','""')+'"'
 }
 const linha=v=>v.map(celula).join(';');
 const percentual=x=>x==null?null:+(x*100).toFixed(2);
 const linhasTexto=linhas.map(a=>{
  const ant=anteriores.get(a.t);
  const dif=ant&&ant.setor===a.setor&&a.data===D.sessao&&a.pos?ant.pos-a.pos:null;
  const lider=a.votos?nomesVotos.filter((n,i)=>a.votos[i]===Math.max(...a.votos)).join(' / '):'';
  return linha([sim(watch.has(a.t)),a.pos,dif,a.t,a.nome,sim(a.lista),a.origemIndice?(typeof a.origemIndice==='number'?'S&P '+a.origemIndice:a.origemIndice==='nasdaq100'?'Nasdaq-100':a.origemIndice==='ftse100'?'FTSE 100':a.origemIndice==='msci'?'MSCI World':String(a.origemIndice)):'',a.parcial76?'Análise parcial':a.decisao,a.prazo,percentual(a.apoio),lider,
    ...(a.anterior||Array(5).fill(null)),...(a.votos||Array(5).fill(null)),
    a.potencial,a.avaliacao,a.upsideAnalistas,a.alvoA??null,a.capGrupo,a.rr,a.atrPct,a.ajustado,a.dataVol,a.volume,a.baseVol,a.varVol,a.vol20,a.valor20,setoresPT[a.setor],a.fin.estado,percentual(a.fin.vendas),a.fin.riscos.length,estadoAcao(a),a.fscore??null,a.piotro?.total??null,a.piotro?.n??null,a.piotro?.data??null,a.pontos,a.preco,a.moeda,a.alvo,a.origem,nome27(a),padrao27(a)?.linhas.length?padrao27(a).m+'M':'',(a.janelas27||[]).map(x=>x.m+'M '+x.nome+' '+num(x.alvo)).join(' | '),a.formacao,a.tendencia,a.ytd,a.supera==null?null:sim(a.supera),a.capUSD,a.fonteCap,a.fr1,a.fr3,a.fr6,a.refFR,a.adx,a.max52,a.min52,a.dist52,a.data,a.problema||"OK",a.alertaFX,...chaves15.filter(k=>k!=='ytd').map(k=>valor15(a,k)),...['a1','a3','a5','a10'].map(k=>a.ret15?.[k]?.[3])])
 });
 return String.fromCharCode(65279)+[linha(cab),...linhasTexto].join(String.fromCharCode(13,10))
}
$('exportar').onclick=()=>{
 if(!linhasCSV.length)return;
 const ficheiro=new Blob([csvTabela(linhasCSV)],{type:'text/csv;charset=utf-8'});
 const link=document.createElement('a');
 link.href=URL.createObjectURL(ficheiro);
 link.download='Acoes_'+($('pesquisaAcoes77').value.trim()?'Pesquisa':(setoresPT[modo]||modo)).replaceAll(' ','_')+'_'+D.data+'.csv';
 document.body.appendChild(link);link.click();link.remove();
 setTimeout(()=>URL.revokeObjectURL(link.href),30000)
};
let setorInteiro=false;


$('abrirSetor').onclick=()=>{setorInteiro=!setorInteiro;render()};
function pts(x){return x==null?'—':x>0?'+'+x:String(x)}
// A tabela larga conserva o seu próprio eixo horizontal em ecrãs estreitos.
function cabecalho87(){
 const tab=$('tab');
 if(!tab||tab.classList.contains('res26'))return;
 const tabela=tab.querySelector('table'),cab=tabela?.tHead;
 if(!cab)return;
 const faixa=$('faixa66'),topo=faixa&&!faixa.hidden?faixa.offsetHeight:0;
 const lateral=window.matchMedia('(max-width:1500px)').matches;
 let dy=0;
 if(lateral){
  const rect=tabela.getBoundingClientRect();
  dy=Math.max(0,Math.min(topo-rect.top,rect.height-cab.offsetHeight))
 }
 const set=(key,n)=>{const v=n+'px';if(tab.style.getPropertyValue(key)!==v)tab.style.setProperty(key,v)};
 set('--topo87',topo);set('--deslocamento87',dy)
}
let pendente87=false;
function agendar87(){
 if(pendente87)return;
 pendente87=true;
 requestAnimationFrame(()=>{pendente87=false;cabecalho87()})
}
window.addEventListener('scroll',agendar87,{passive:true});
window.addEventListener('resize',agendar87);
if(typeof ResizeObserver!=='undefined'){
 const obs87=new ResizeObserver(agendar87);
 for(const el of [$('tab'),$('faixa66'),document.body])if(el)obs87.observe(el)
}
let simples26=true,pag26=0;
const tam26=50;
try{simples26=localStorage.getItem('sp500.vista26')!=='completa'}catch{}
function vista26(){
 $('tab').classList.toggle('res26',simples26);
 $('res26').setAttribute('aria-pressed',String(simples26));
 $('tudo26').setAttribute('aria-pressed',String(!simples26));
 $('mobile26').hidden=!simples26;
}
for(const id of ['res26','tudo26'])$(id).onclick=()=>{
 simples26=id==='res26';
 try{localStorage.setItem('sp500.vista26',simples26?'resumo':'completa')}catch{}
 render(pag26)
};
function setores26(fechado){
 $('sec').hidden=fechado;
 $('setores26').textContent=fechado?'Mostrar setores':'Recolher';
 $('setores26').setAttribute('aria-expanded',String(!fechado))
}
$('setores26').onclick=()=>setores26(!$('sec').hidden);
setores26(false);
$('ord26').innerHTML='<option value="">Ordem inicial</option>'+colunas.filter(c=>!c[0].startsWith('ret_')).map(c=>'<option value="'+c[0]+'">'+e(c[1])+'</option>').join('');
$('ord26').onchange=()=>{const k=$('ord26').value;criterios=[];if(k)ordenarPor(k);else{guardarVista();render()}};
$('inv26').onclick=()=>{if(criterios.length)ordenarPor(criterios[0].k)};
$('prazo26').innerHTML=chaves15.map(k=>'<option value="'+k+'">'+prazos15[k]+'</option>').join('');
$('prazo26').onchange=()=>{periodo15=$('prazo26').value;filtrar()};
function resumo26(l,pag){
 vista26();
 $('prazo26').value=periodo15;
 $('ord26').value=criterios[0]?.k||'';
 $('inv26').disabled=!criterios.length;
 $('inv26').textContent=criterios.length?(criterios[0].d===1?'↑ Crescente':'↓ Decrescente'):'Inverter';
 pag26=Math.min(Math.max(0,Math.ceil(l.length/tam26)-1),Number.isInteger(pag)?pag:0);
 const i=pag26*tam26;
 for(const id of ['antes26','depois26']){
  const nav=$(id);
  nav.innerHTML=l.length<=tam26?'':'<button '+(i?'':'disabled')+'>Anterior</button><span>'+(i+1)+'–'+Math.min(i+tam26,l.length)+' de '+l.length+'</span><button '+(i+tam26<l.length?'':'disabled')+'>Seguinte</button>';
  nav.querySelectorAll('button').forEach((b,j)=>b.onclick=()=>{render(pag26+(j?1:-1));$('painel26').scrollIntoView()})
 }
 return l.slice(i,i+tam26)
}
function render(pagina=0){
 pintarCriterios();

 const q=termoBusca($('pesquisaAcoes77').value)||normalizarBusca($('pesquisaAcoes77').value);
 const emSetor=!!setoresPT[modo]&&!q;
 const pessoal79=listaPessoal79(modo),emLista79=!!pessoal79&&!q;
 D.setores.forEach((s,i)=>$('sec').children[i+2].setAttribute('aria-pressed',String(!q&&modo===s.nome)));
 const emWatch=modo==='watch'&&!q;
 $('minhas79').setAttribute('aria-pressed',String(modo==='minhas79'&&!q));
 $('watch').setAttribute?.('aria-pressed',String(emWatch));
 $('abrirSetor').hidden=!emSetor;
 $('abrirSetor').textContent=setorInteiro?'Ver seleção do setor':'Ver todas as empresas do setor';
 const universoCap=D.acoes.filter(a=>passa(a,true));
 const base=universoCap.filter(a=>q?corresponde(a,q):
 pessoal79?pessoal79.has(a.t):modo==='lista'?a.lista:modo==='todos'||(modo==='sel'?a.selecionada:modo===a.setor&&(a.selecionada||setorInteiro)));
 for(const b of $('caps').children){
  const universo=emSetor&&!setorInteiro?universoCap.filter(a=>a.setor===modo):base;
  const alvo=universo.filter(a=>b.nomeCap==='Todas'||(a.capGrupo||'Sem dados')===b.nomeCap);
  const total=emSetor&&!setorInteiro?alvo.sort(comparar).filter(a=>a.decisao.startsWith('Compra')).slice(0,10):alvo;
  b.textContent=b.nomeCap+' · '+(total.length+(total===alvo?0:alvo.filter(a=>a.lista&&!total.includes(a)).length))
 }
 const l=base.filter(a=>incluirCap(a)).sort((a,b)=>(q?Number(b.t===q)-Number(a.t===q):0)||compararVista(a,b));



 const visiveis26=resumo26(l,pagina);
 linhasCSV=l;
 $('exportar').disabled=!l.length;
 $('exportar').textContent='Exportar CSV ('+l.length+')';
 $('tit').textContent=(q?'Pesquisa':({watch:'Watch List',minhas79:'Minhas ações',lista:'★ Lista fixa',sel:'Compra forte, compra e lista fixa',todos:'Todas as ações'}[modo]||setoresPT[modo]))+' · '+l.length+(emLista79?' de '+D.acoes.filter(a=>pessoal79.has(a.t)).length:'')+(minimoGR?' · G/R '+(minimoGR===1?'> 1':minimoGR===2?'≥ 2':'≥ 1,5'):'');
 if($('det').dataset)$('det').dataset.ativo='';
 $('det').innerHTML='';
 $('tab').innerHTML=l.length?'<table><colgroup><col style="width:2%"><col style="width:3%"><col style="width:7%"><col style="width:5.8%"><col style="width:5%"><col style="width:5%"><col style="width:4%"><col style="width:10%"><col style="width:3%"><col style="width:4%"><col style="width:4.2%"><col style="width:5%"><col style="width:6%"><col style="width:8%"><col style="width:6%"><col style="width:5%"><col style="width:5%"><col style="width:3%"><col style="width:4%"><col style="width:4%"><col style="width:3%"><col style="width:4%"></colgroup><thead><tr><th title="Marca ou desmarca a caixa para adicionar ou retirar a ação da Watch List.">☑</th>'+cabecalhos()+'</tr></thead><tbody>'+visiveis26.map(a=>`<tr class="${a.decisao==='Venda'?'venda':''}" style="--cor:${cores[a.setor]||'#657888'}" data-t="${e(a.t)}"><td><input type=checkbox aria-label="Watch List ${e(a.t)}" ${watch.has(a.t)?'checked':''}><td>${posicao(a)}<td><b>${a.lista?'<span class=fav>★</span> ':''}${e(a.t)}</b><small>${e(setoresPT[a.setor]||a.setor)}</small><small class="empresa" title="${e(a.nome)}">${e(a.nome)}${a.indice?' · '+(typeof a.origemIndice==='number'?'S&amp;P '+a.origemIndice:a.origemIndice==='nasdaq100'?'Nasdaq-100':a.origemIndice==='ftse100'?'FTSE 100':a.origemIndice==='msci'?'MSCI World':e(a.origemIndice)):a.externa?' · Yahoo Finance':a.adicional?' · Análise adicional':' · Lista fixa'}</small>${a.externa?'<small>Externa · '+e(a.data)+'</small>':''}<td><b class="sinal26 d${ordem.indexOf(a.decisao)}">${a.parcial76?'Análise parcial':a.decisao}</b>${a.problema?'<small class=n>'+e(a.problema)+' · '+e(a.data)+'</small>':''}${prazo(a)}${a.cache75&&a.serie?'<small title="Fecho recuperado da cache">Cache · '+e(a.data)+'</small>':''}<td>${a.serie?'<button class="p14" title="Análise técnica · Ver pontos obtidos e em falta">'+estadoAcao(a)+'</button>':'—'}<td>${botao18(a)}<td>${e(a.tendencia)} ${a.serie?'<small>'+pts(({Alta:2,Baixa:-2,Lateral:0})[a.tendencia])+' pts</small>':''}<td>${barras(a)}<td>${num(a.rr)}<td class="campoCap">${capital(a)}<td>${extremos85(a)}<td>${num(a.preco)} ${a.moeda}<td>${cel15(a)}<td>${parAlvos(a,false)}<td>${parAlvos(a,true)}<td class="campoFin">${etiqueta(a)}<td><b class="${a.avaliacao==='Subvalorizada'?'p':a.avaliacao==='Sobrevalorizada'?'n':''}">${a.avaliacao==='Subvalorizada'?'Subvaloriz.':e(a.avaliacao||'Sem dados')}</b><small>${a.upsideAnalistas!=null?'Consenso '+pct(a.upsideAnalistas):''}</small><td>${a.atrPct==null?'—':num(a.atrPct)+'%'}<td>${num(a.ajustado)}<td>${volumeDiario(a)}<td>${pp14(a.fr3)}<td>${a.supera==null?'—':a.supera?'Sim':'Não'}</tr>`).join('')+'</tbody></table>':emLista79?(pessoal79.size?'Nenhuma ação marcada corresponde aos filtros. Usa «Limpar filtros» para ver a lista completa.':modo==='minhas79'?'A tua lista ainda está vazia. Abre a Watch List ou pesquisa uma empresa e seleciona «+ Minhas ações» junto ao símbolo.':'Marca uma ação em Todas as ações para a veres aqui.'):'Sem resultados.';
 if(emLista79){
  for(const t of pessoal79)if(!D.acoes.some(a=>a.t===t)){
   const b=document.createElement('button');b.textContent=t+' · Fora da análise · Remover';b.onclick=()=>modo==='minhas79'?marcarMinha79(t,false):marcar(t,false);$('tab').appendChild(b)
  }
 }

 if(!l.length)$('tab').insertAdjacentHTML('afterbegin','<label>Rentabilidade '+seletor15()+'</label> ');
 if($('periodo15'))$('periodo15').onchange=ev=>{
  periodo15=ev.target.value;
  filtrar()
 };
 for(const b of $('tab').querySelectorAll('button.ordenar'))b.onclick=()=>ordenarPor(b.dataset.chave);
 if(simples26&&l.length){
  const larguras=[2.5,4,10,8.8,6,7,0,12,4,5.5,5.2,7,8,11,9,0,0,0,0,0,0,0];
  $('tab').querySelectorAll('col').forEach((col,i)=>{col.style.width=larguras[i]+'%';col.hidden=!larguras[i]})
 }
 for(const r of $('tab').querySelectorAll('tbody tr')){
  if(simples26)for(const [i,nome] of [[4,'Análise técnica /9'],[5,'Solidez financeira /9'],[7,'Analistas · Compra forte + Compra'],[8,'Ganho/risco'],[9,'Dimensão'],[10,'Máx. / Mín. 52 sem.'],[11,'Preço'],[12,'Rentabilidade · '+prazos15[periodo15]],[13,'Preço alvo'],[14,'Potencial de lucro']])r.cells[i].dataset.label=nome;
  const t=r.dataset.t, check=r.querySelector('input');
  botaoMinha79(r,t);marcar66(r,t);
  check.onchange=()=>marcar(t,check.checked);
  r.onclick=ev=>{
   if(ev.target.closest('.pick66'))return;
   if(ev.target.closest('td')===check.parentElement)return;
   if(ev.target.closest('.mais27'))return comparar27(D.acoes.find(a=>a.t===t));
   if(ev.target.closest('.abrir15'))return abrir15(D.acoes.find(a=>a.t===t));
   if(ev.target.closest('.f18'))return detalhe18(D.acoes.find(a=>a.t===t));
   if(ev.target.closest('.p14'))return resumo17(D.acoes.find(a=>a.t===t));
   if(ev.target.closest('.campoFin,.campoCap,.analiseVotos'))ficha(D.acoes.find(a=>a.t===t));else detalhe(t)
  }
 }
 agendar87();
}
const explica={
 'Ombro-cabeça-ombro':'Três máximos, com o central mais alto. A projeção subtrai à linha de pescoço a distância até à cabeça.',
 'OCO invertido':'Três mínimos, com o central mais baixo. A projeção soma à linha de pescoço a distância até à cabeça.',
 'Fundo duplo confirmado':'Dois mínimos próximos. Soma-se à resistência ultrapassada a distância entre a resistência e o segundo fundo.',
 'Topo duplo confirmado':'Dois máximos próximos. Subtrai-se ao suporte perdido a distância entre o segundo topo e o suporte.',
 'Triângulo ascendente':'Mínimos ascendentes e resistência quase horizontal. A projeção soma a amplitude à resistência e depende da rutura em alta.',
 'Triângulo descendente':'Máximos descendentes e suporte quase horizontal. A projeção subtrai a amplitude ao suporte e depende da rutura em baixa.',
 'Triângulo simétrico':'Máximos descendentes e mínimos ascendentes. Sem direção confirmada, não há alvo da formação.',
 'Sem formação clara':'O algoritmo não identificou um padrão nas últimas 120 sessões.'
};
function prazo(a){
 if(!a.prazo||!['Compra','Compra forte'].includes(a.decisao))return '';
 const texto={'Ambos':'1 a 4 semanas e mais de 1 até 6 meses','Curto prazo':'1 a 4 semanas','Médio prazo':'Mais de 1 até 6 meses'}[a.prazo];
 return '<small class="prazo" title="'+texto+'">'+e(a.prazo)+'</small>'
}
function temas2027Bloco(a){
 const tm=a.temas2027;
 if(!tm||!Array.isArray(tm.areas)||!tm.areas.length)return '';
 const papel=tm.papel||'Participante';
 const cls=papel==='Única'?'papel-unica':papel==='Crítica'?'papel-critica':papel==='Relevante'?'papel-relevante':'papel-participante';
 const abrangencia=tm.areas.length>1?'Múltiplas áreas ('+tm.areas.length+')':'1 área';
 return `<div class="temas2027"><b>Áreas de desenvolvimento 2027</b> · ${e(abrangencia)} · <span class="papel2027 ${cls}">${e(papel)}</span><div class="chips2027">${tm.areas.map(x=>'<span class="chip2027">'+e(x)+'</span>').join('')}</div><small>${e(tm.nota||'')}</small></div>`;
}
function extremos85(a){
 const valor=(rotulo,v)=>'<span class="nivel85" title="'+rotulo+' · 52 semanas"><small>'+rotulo+'</small> '+(Number.isFinite(v)?'<b class="max67">'+num(v)+'</b> <span class="iso67">'+e(a.moeda||'')+'</span>':'—')+'</span>';
 const nota=a.max52==null?'Sem 252 sessões disponíveis':a.dist52==null?'':'Distância ao máximo '+num(a.dist52)+'%';
 return '<span class="faixa85" title="'+nota+'">'+valor('Máx.',a.max52)+valor('Mín.',a.min52)+'</span>'
}
function leituraTecnica(a){
 if(!a.serie)return '<div class="motivo">'+e(a.problema||a.formacao)+'</div>';
 const pts=a.pontos, sinais=a.ind.map(i=>i[2]), soma=sinais.reduce((x,y)=>x+y,0);
 const tend={Alta:2,Baixa:-2,Lateral:0}[a.tendencia],forma=a.pontosFormacao;
 const ass=x=>x>0?'+'+x:x<0?'−'+Math.abs(x):'0';
 const compra=pts>=3;
 const txt={
  'Venda':'A pontuação ficou abaixo de −2, o limite de venda do modelo.',
  'Manter':'A pontuação ficou entre −2 e +2. O modelo não encontrou força suficiente para mudar para compra ou venda.',
  'Compra':pts>=7?'A pontuação atingiu o limiar técnico de compra forte, mas faltou a confirmação dos analistas.':'A pontuação atingiu os 3 pontos necessários para compra e ficou abaixo dos 7 exigidos para compra forte.',
  'Compra forte':'A pontuação atingiu pelo menos 7 pontos e os analistas cumpriram os dois critérios de confirmação.'
 }[a.decisao];
 const direcao=tend===2?'O fecho supera a média de 50 sessões, que está acima da média de 200. A tendência de alta acrescenta 2 pontos.':
 tend===-2?'O fecho está abaixo da média de 50 sessões, que está abaixo da média de 200. A tendência de baixa retira 2 pontos.':
 'O fecho e as médias de 50 e 200 sessões não estão alinhados numa direção. A tendência lateral vale 0 pontos.';
 const pad=a.formacao==='Sem formação clara'?'Nas últimas 120 sessões, o modelo não identificou uma formação clara. A componente gráfica vale 0 pontos.':
 '«'+e(a.formacao)+'» '+(forma>0?'acrescenta 2 pontos pelo sinal de alta.':forma<0?'retira 2 pontos pelo sinal de baixa.':'vale 0 pontos porque a direção permanece indefinida.')+
 (a.formacao.startsWith('Triângulo')&&forma?' A projeção depende da confirmação da rutura.':'');
 const frase=[
  sinais[0]>0?'O fecho supera a média exponencial de 20 sessões ('+num(a.emaAtual)+').':'O fecho não supera a média exponencial de 20 sessões ('+num(a.emaAtual)+').',
  sinais[1]>0?'O PPO (SMA 10 vs. SMA 30) está positivo, confirmando momentum de curto/médio prazo.':'O PPO (SMA 10 vs. SMA 30) está negativo ou nulo.',
  sinais[2]>0?'O MACD está acima da linha de sinal, o que favorece a compra.':'O MACD não supera a linha de sinal, o que pesa contra a compra.',
  sinais[3]>0?'O preço subiu nas últimas 10 sessões.':'O preço não subiu nas últimas 10 sessões.',
  a.rsiAtual==null?'O RSI está indisponível.':a.rsiAtual>70?'O RSI de '+num(a.rsiAtual)+' ultrapassa 70. O modelo penaliza a possível sobrecompra.':a.rsiAtual<45?'O RSI de '+num(a.rsiAtual)+' está abaixo de 45 e indica fraqueza nesta regra.':'O RSI de '+num(a.rsiAtual)+(sinais[4]>0?' contribui para o sinal de compra.':' é neutro segundo esta regra.'),
  sinais[5]===0?'O estocástico está na zona que o modelo considera neutra.':sinais[5]>0?'No estocástico, %K supera %D.':'No estocástico, %K não supera %D.',
  sinais[6]>0?'O OBV subiu em 20 sessões, sinal de pressão compradora pelo volume.':'O OBV não aumentou em 20 sessões. O volume não confirma pressão compradora.'
 ];
 const positivos=sinais.filter(x=>x>0).length,negativos=sinais.filter(x=>x<0).length;
 const evidencias=sentido=>[2,0,4,6,3,1,5].filter(i=>sinais[i]===sentido);
 const mais=evidencias(1),menos=evidencias(-1);
 const principal=compra?mais:pts<=-3?menos:positivos>=negativos?mais:menos;
 const outro=principal===mais?menos:mais;
 const frases=principal.slice(0,outro.length?1:2).concat(outro.slice(0,1)).map(i=>frase[i]).join(' ');
 let analistas='';
 if(pts>=7){
  analistas='<p><b>Analistas</b> · '+(a.decisao==='Compra forte'?'Confirmam o sinal técnico de compra forte.':a.media==null||a.n==null?'Dados insuficientes para confirmar a compra forte.':'O consenso não cumpre os critérios de compra forte.')+'</p>';
 }
 const alerta=a.alvo!=null&&a.alvo<a.preco&&compra?'O alvo gráfico está abaixo do preço, em conflito com a decisão de compra.':a.rrReal!=null&&a.rrReal<1&&compra?'A distância ao alvo é inferior à distância ao stop.':a.alvo==null&&compra?'Não há um alvo ativo para avaliar a relação ganho/risco.':'';
 return `<section class="motivo ${compra?'favoravel':pts<=-3?'desfavoravel':''}"><h3>${e(a.decisao)} · ${ass(pts)} ${Math.abs(pts)===1?'ponto':'pontos'}</h3>
 <p>${txt}</p><p><b>Indicadores</b> · ${positivos} ${positivos===1?'favorável':'favoráveis'}, ${negativos} ${negativos===1?'desfavorável':'desfavoráveis'} e ${7-positivos-negativos} ${positivos+negativos===6?'neutro':'neutros'}. ${frases}</p>
 <p><b>Tendência e formação da pontuação · 120 sessões</b> · ${direcao} ${pad}</p>${analistas}
 ${alerta?'<p class="n"><b>Atenção</b> · '+alerta+'</p>':''}
 <div class="conta"><span>Indicadores <b>${ass(soma)}</b></span><span>Tendência <b>${ass(tend)}</b></span><span>Formação <b>${ass(forma)}</b></span><strong>Total ${ass(pts)}</strong></div>
 <details><summary>Como contribuíram os sete indicadores?</summary>${frase.map((x,i)=>'<p><b>'+ass(sinais[i])+'</b> · '+x+'</p>').join('')}</details></section>`
}
function justificacao(a){
 if(!a.prazo)return '';
 const n=a.ind.slice(0,4).filter(i=>i[2]>0).length;
 const curto=n>=3||(n===2&&a.ind[6][2]>0);
 const medio=a.prazo!=='Curto prazo';
 return '<p><b>Curto prazo · 1 a 4 semanas</b> · '+(curto?'Favorável':'Sem confirmação')+' · '+n+' de 4 sinais rápidos positivos. OBV '+e(a.ind[6][1])+'.</p>'+
 '<p><b>Médio prazo · mais de 1 até 6 meses</b> · '+(medio?'Favorável':'Sem confirmação')+' · '+(a.tendencia==='Alta'?'Preço acima da média de 50 sessões, que supera a de 200.':medio?'Formação de alta · '+e(a.formacao)+'.':'Sem tendência de alta nem formação positiva.')+'</p>'+
 '<small>O horizonte indica a duração típica considerada nesta regra. Não prevê quando o alvo será atingido.</small>'
}
function alvoForm(a){
 return a.origem==='altura da formação'?a.alvo:null
}
function padrao(a){
 if(!a.serie)return e(a.formacao);
 const v=alvoForm(a);
 return e(a.formacao)+(v!=null?'<small>Alvo '+num(v)+' '+a.moeda+' · '+pct(a.potencial)+'</small>':a.linhas.length?'<small>Sem alvo ativo</small>':'')
}
async function ficheiro25(url){
 const r=await fetch(url,{signal:typeof AbortSignal.timeout==="function"?AbortSignal.timeout(45000):undefined,credentials:'same-origin'});
 if(!r.ok)throw Error('HTTP '+r.status);
 return r.json()
}
function abrir25(a){
 const box=$('det');
 box.textContent='A carregar o gráfico de '+a.t+'…';
 box.scrollIntoView();
 const id=a.t;
 if(!a.pedido25)a.pedido25=ficheiro25(a.ficheiro25).then(d=>{
  if(!Array.isArray(d)||d.length!==4||d.some(x=>!Array.isArray(x)||x.length!==d[0].length)||d[0].at(-1)!==a.data)throw Error('Sessão diferente');
  a.curto25=d;prepararGrafico(a,...d)
 }).finally(()=>{delete a.pedido25});
 a.pedido25.then(()=>{if(box.dataset.ativo===id)detalhe(id)}).catch(()=>{
  if(box.dataset.ativo!==id)return;
  a.falhou26=true;
  detalhe(id);
  delete a.falhou26;
  const erro=document.createElement('p');erro.textContent='Histórico temporariamente indisponível. ';box.prepend(erro);
  const b=document.createElement('button');b.textContent='Tentar novamente';b.onclick=()=>detalhe(id);erro.append(b)
 })
}
async function ampliar25(a,m){
 if((!a.ficheiro25&&!a.limitado25)||a.completo25)return '';
 if(!a.arquivo25){
  if(!a.carregar25)a.carregar25=ficheiro25(a.longo25).finally(()=>{delete a.carregar25});
  const anterior=await a.carregar25;
  if(a.completo25)return '';
  prepararGrafico(a,...a.curto25,anterior);
  a.arquivo25=true
 }
 if(m||a.max25){if(a.max25)a.completo25=true;return ''}
 if(!a.maxPedido26)a.maxPedido26=(D.servico25?ficheiro25(D.servico25+'/historico?q='+encodeURIComponent(a.t)):consultarYahoo('historico',a.t)).finally(()=>{delete a.maxPedido26});
 const r=await a.maxPedido26;
 if(a.completo25)return '';
 if(r?.t!==a.t||!Array.isArray(r.graf))throw Error('Sem serviço');
 const [datas,c,k,v]=r.graf, end=datas.indexOf(a.data);
 if(end<0||Math.abs(c[end]/a.graf[1].at(-1)-1)>.001)throw Error('Histórico incompatível');
 if(end+1<a.graf[0].length)throw Error("Histórico incompleto");
 prepararGrafico(a,...[datas,c,k,v].map(x=>x.slice(0,end+1)));
 a.completo25=true;
 return ''
}
function historico(a){
 if(Array.isArray(a.graf))return;
 if(a.historicoExt){prepararGrafico(a,...a.historicoExt);return}
 if(typeof a.graf!=='number')return;
 const el=$('graf-'+a.graf);
 if(!el){
   const id='graf-'+a.graf;
   if(document.readyState!=='loading')return false;
   const observer=new MutationObserver(()=>{
     if($('det').dataset.ativo!==a.t){observer.disconnect();return}
     if($(id)?.textContent.endsWith(']')){observer.disconnect();detalhe(a.t)}
   });
   observer.observe(document.body,{childList:true,subtree:true,characterData:true});
   return false
 }
 const [cal,c,k,vol,antigo]=JSON.parse(el.textContent);
 prepararGrafico(a,D.calendarios[cal],c,k,vol,antigo);
}
function prepararGrafico(a,datas,c,k,vol,antigo){
 if(antigo){
  const view=new DataView(Uint8Array.from(atob(antigo),x=>x.charCodeAt(0)).buffer);
  const dias=[],fechos=[],osc=[],volumes=[];
  for(let i=0;i<view.byteLength;i+=16){
   dias.push(new Date(view.getInt32(i,true)*86400000).toISOString().slice(0,10));
   fechos.push(view.getFloat32(i+4,true));
   const x=view.getFloat32(i+8,true),v=view.getFloat32(i+12,true);
   osc.push(Number.isFinite(x)?x:null);volumes.push(Number.isFinite(v)?v:null);
  }
  datas=dias.concat(datas);c=fechos.concat(c);k=osc.concat(k);vol=volumes.concat(vol)
 }
 const media=(v,n)=>{let soma=0;return v.map((x,i)=>{
   soma+=x||0;if(i>=n)soma-=v[i-n]||0;
   return i<n-1||v[i-n+1]==null?null:soma/n
 })};
 const ema=(v,r)=>{let m=v[0];return v.map(x=>m+=r*(x-m))};
 const sub=(u,v)=>u.map((x,i)=>v[i]==null?null:x-v[i]);
 const macd=sub(ema(c,.15),ema(c,.075));
 const dif=c.map((x,i)=>i?x-c[i-1]:0);
 const soma14=v=>v.reduce((p,x)=>p+Math.max(0,x),0);
 const rsi=c.map((_,i)=>{
  if(i<14)return null;
  const janela=dif.slice(i-13,i+1),up=soma14(janela),down=soma14(janela.map(x=>-x));
  return up+down?100*up/(up+down):null
 });
 let obv=0;const m30graf=media(c,30);
 a.graf=[datas,c,ema(c,2/21),media(c,50),media(c,200),macd,ema(macd,.2),rsi,k,media(k,3),
 vol.map(x=>x==null?null:x/1e6),vol.map((x,i)=>x==null?null:(obv+=Math.sign(dif[i])*x)/1e6),sub(media(c,10),media(c,30)).map((v,i)=>v==null||!m30graf[i]?null:100*v/m30graf[i]),c.map((x,i)=>i<10?null:x-c[i-10])];
 if(a.parcial76)for(const [j,n] of [[2,20],[5,26],[6,34],[9,13]])a.graf[j]=a.graf[j].map((x,i)=>i+1<n?null:x);
}
function detalhe(t){
 const a=D.acoes.find(x=>x.t===t);
 const box=$('det');
 if(box.dataset)box.dataset.ativo=t;
 if(a.ficheiro25&&!a.falhou26&&!Array.isArray(a.graf)){abrir25(a);return}
 if(historico(a)===false){box.textContent=document.readyState==='loading'?'A carregar o histórico de '+t+'…':'Histórico indisponível';box.scrollIntoView();return}
 box.innerHTML=`<button id="sair" style="float:right">Fechar ×</button><h2>${e(t)} · ${e(a.nome)}</h2><button id="abrirFin">Empresa, notícias e riscos</button>`;
 box.insertAdjacentHTML('beforeend',painel14(a));
 if(a.serie)$('verHist14').onclick=()=>abrirHist14(a);
 if(!a.graf)box.insertAdjacentHTML('beforeend','<p>'+e(a.formacao)+' · '+e(a.data)+'</p>');
 else box.insertAdjacentHTML('beforeend',`
 <p><b>Fecho ajustado · ${num(a.preco)} ${a.moeda}</b> ${prazo(a)}</p>
 ${leituraTecnica(a)}
 ${temas2027Bloco(a)}
 <p id="prazos">${[1,3,6,12,24].map(m=>'<button data-m="'+m+'">'+m+(m===1?' mês':' meses')+'</button>').join('')}
 <button data-m="60">5 anos</button> <button data-m="0" title="Todo o histórico disponível desta ação">Máx.</button>
 <label><input type=checkbox id=medias checked> Médias</label> <label><input type=checkbox id=linhas checked> Formação e níveis</label>
 <label><input type=checkbox id=ath69 ${a.pico69?.[0]>0?'':'disabled'}> Normalizar pelo máximo histórico</label>
 <label><input type="checkbox" id="ret84"> Retorno acumulado vs. S&amp;P 500</label></p>
 <div role="status" id="aviso84"></div><small id="nota69"></small>
 <div id=formGraf27></div><small id="aviso25" role="status"></small><small id="intervalo20"></small><div id=leitura></div><div id=precoGraf></div>
 <label>Indicador <select id=indicador>${['MACD e sinal','RSI 14','Estocástico K e D','Volume (milhões)','OBV (milhões)','PPO 10−30 (%)','Momento 10'].map((x,i)=>'<option value="'+i+'">'+x+'</option>').join('')}</select></label>
 <div id=indicGraf></div><section id="interpretacao21" aria-label="Interpretação do indicador" style="padding:12px 16px;background:#f6f9fb;border-left:4px solid #176a70;border-radius:6px;color:#183745"></section><p>Passa o cursor para consultar uma sessão. Clica no preço ou nas barras dos analistas para ver a empresa e as notícias. As linhas a roxo mostram a formação da janela indicada. Acima de seis meses, a análise destaca os últimos seis meses.</p>
 ${justificacao(a)}<div class="nota"><b>Referência da tabela · ${e(a.origem)}</b> · ${a.alvo==null?semProjecao72(a):num(a.alvo)+' '+e(a.moeda)+' · '+pct(a.potencial)}
 <p>Stop técnico ${num(a.stop)} ${a.stop?a.moeda:''} · Ganho/risco ${num(a.rr)} · Alvo médio dos analistas ${num(a.alvoA)} ${a.alvoA?a.moeda:''}</p></div>
 <table><thead><tr><th>Indicador<th>Última sessão<th>Sinal</tr></thead><tbody>${a.ind.map(i=>`<tr><td>${i[0]}<td>${i[1]}<td class=${i[2]<0?'n':'p'}>${i[2]>0?'Favorável':i[2]<0?'Desfavorável':'Neutro'}</tr>`).join('')}</tbody></table>
 ${D.demo?'':'<p><a target=_blank rel=noopener href="https://finance.yahoo.com/quote/'+encodeURIComponent(t)+'/analysis/">Consultar analistas</a></p>'}`);
 box.insertAdjacentHTML('beforeend','<h3>Recomendações dos analistas</h3>'+barras(a));
 $('sair').onclick=()=>{box.innerHTML='';const linha=Array.from($('tab').querySelectorAll('tbody tr')).find(r=>r.dataset.t===t);(linha||$('tit')).scrollIntoView({block:'center'})};
 $('abrirFin').onclick=()=>ficha(a);
 for(const b of box.querySelectorAll('.analiseVotos'))b.onclick=()=>ficha(a);
 if(a.graf){
  if(a.parcial76){
    const sel=$('indicador');
    Array.from(sel.options).forEach((o,i)=>o.disabled=a.graf[1].length<[34,15,13,1,2,30,11][i]);
    sel.value=Array.from(sel.options).find(o=>!o.disabled).value;
  }
  let escolhido=a.escolha27??a.janelas27?.indexOf(padrao27(a));
  delete a.escolha27;
  let meses=a.janelas27?.[escolhido]?.m||6;
  const atualizar=()=>{
    const f=indicador27(a,meses,escolhido);
    if($('escolher27'))$('escolher27').onchange=ev=>{escolhido=+ev.target.value;atualizar()};
    grafico(a,meses,f)
  };
  let seq25=0;
  for(const b of $('prazos').querySelectorAll('button'))b.onclick=async()=>{
   const n=++seq25,m=+b.dataset.m,av=$('aviso25');
   av.textContent='';
   if((a.ficheiro25||a.limitado25)&&(m===0||m===60)){
    av.textContent='A carregar histórico…';
    try{await ampliar25(a,m);if(n!==seq25||!av.isConnected)return;av.textContent=''}
    catch{
     if(n!==seq25||!av.isConnected)return;
     av.textContent=a.arquivo25?'Máximo integral indisponível. Mostra-se o arquivo local. Ativa o serviço de históricos para tentar obter mais sessões.':'Não foi possível ler o histórico. Tenta novamente.';
     if(!a.arquivo25)return
    }
   }
   meses=m;escolhido=-1;atualizar()
  };
  const ret84=$('ret84');
  ret84.onchange=async()=>{
   const aviso=$('aviso84');
   aviso.textContent='';
   if(ret84.checked&&!spyDados66?.size){
    aviso.textContent='A carregar a referência do S&P 500…';
    try{
     const pares=D.spy66?await ficheiro25(D.spy66):JSON.parse($('spy66')?.textContent||'[]');
     const ref=new Map(pares.filter(([d,v])=>Number.isFinite(v)&&v>0));
     if(!ref.size)throw Error();
     spyDados66=ref
    }catch{
     if(ret84!==$('ret84')||!ret84.checked)return;
     ret84.checked=false;
     aviso.textContent='Histórico do SPY indisponível. Mantém-se o gráfico de preços.';
     atualizar();return
    }
   }
   if(ret84!==$('ret84'))return;
   aviso.textContent='';atualizar()
  };
  for(const id of ['indicador','medias','linhas','ath69'])$(id).onchange=atualizar;
  atualizar();
 }
 box.scrollIntoView()
}
function interpretar21(g,i,j){
 const x=g[j][i],y=g[j+1]?.[i],fmt=v=>v.toLocaleString('pt-PT',{maximumFractionDigits:Math.abs(v)<0.01?5:2});
 const falta=[null,null,'Dados insuficientes para avaliar esta sessão.'];
 const sinal=(s,msg)=>[s,-s,msg];
 const rel=s=>s>0?'acima de':s<0?'abaixo de':'ao nível de';
 if(!Number.isFinite(x))return falta;
 if(j===5||j===8){
  if(!Number.isFinite(y))return falta;
  const d=Math.sign(x-y);
  if(j===5)return sinal(d,'MACD '+fmt(x)+' '+rel(d)+' '+fmt(y)+' (linha de sinal). '+(d>0?'O impulso favorece a subida.':d<0?'O impulso favorece a descida.':'As duas linhas coincidem.'));
  const msg='%K '+fmt(x)+' '+rel(d)+' '+fmt(y)+' (%D). ';
  if(x>80)return sinal(0,msg+'Acima de 80, o modelo aguarda confirmação de uma mudança de direção.');
  return sinal(d,msg+(d>0?'O impulso de curto prazo é positivo.':d<0?'O impulso de curto prazo é negativo.':'Sem direção definida.')+(x<20?' A sobrevenda, por si só, não confirma recuperação.':''));
 }
 if(j===7){
  const msg='RSI de 14 sessões em '+fmt(x)+'. ';
  if(x>70)return [-1,0,msg+'Acima de 70, o modelo penaliza a compra por sobrecompra. A tendência pode continuar.'];
  if(x<45)return sinal(-1,msg+(x<30?'Zona de sobrevenda. A pressão vendedora ainda domina, mas pode haver recuperação.':'Abaixo de 45, o impulso é fraco.'));
  return x>50?sinal(1,msg+'Acima de 50 e até 70, o impulso é positivo.'):sinal(0,msg+'Entre 45 e 50, o modelo não identifica uma direção clara.');
 }
 if(j===10){
  const vs=g[10].slice(Math.max(0,i-10),i);
  if(vs.length<10||!vs.every(Number.isFinite)||x<=0)return falta;
  const m=vs.reduce((a,b)=>a+b,0)/10;
  if(!m||!(g[1][i-1]>0))return falta;
  const r=100*(g[1][i]/g[1][i-1]-1);
  return sinal(x>m?Math.sign(r):0,'Volume de '+fmt(x)+' milhões de ações, face à média de '+fmt(m)+' milhões nas 10 sessões anteriores. O preço '+(r?'variou '+fmt(r)+'%. ':'ficou estável. ')+(x>m&&r?'O volume acima da média reforça a '+(r>0?'subida.':'queda.'):'Sem confirmação de direção pelo volume.'));
 }
 if(j===11){
  const prev=g[11][i-20];
  if(!Number.isFinite(prev))return falta;
  return sinal(Math.sign(x-prev),'OBV de '+fmt(x)+' milhões. Em 20 sessões, '+(x===prev?'manteve-se estável.':(x>prev?'subiu ':'desceu ')+fmt(Math.abs(x-prev))+' milhões. O volume predominou nas sessões de '+(x>prev?'subida.':'queda.')));
 }
 if(j===12)return sinal(Math.sign(x),'PPO de '+fmt(x)+'%. A média de 10 sessões está '+rel(x).slice(0,-2)+'da média de 30 sessões.');
 return sinal(Math.sign(x),'Momento de 10 sessões. '+(x?'O preço está '+fmt(Math.abs(x))+' unidades monetárias '+(x>0?'acima':'abaixo')+' do fecho de há 10 sessões.':'O preço coincide com o fecho de há 10 sessões.'));
}
function mostrar21(g,i,j){
 const [c,v,msg]=interpretar21(g,i,j);
 const etiqueta=(titulo,s)=>'<b style="display:inline-block;padding:4px 9px;border-radius:6px;margin:3px 8px 3px 0;background:'+(s>0?'#ddf5e9;color:#07543e':s<0?'#fce5e4;color:#92232d':'#e6edf3;color:#304655')+'">'+titulo+' · '+(s==null?'Sem dados':s>0?'Favorável':s<0?'Desfavorável':'Neutra')+'</b>';
 $('interpretacao21').innerHTML=etiqueta('Compra',c)+etiqueta('Venda',v)+'<small style="display:inline-block">'+g[0][i].split('-').reverse().join('/')+(i===g[0].length-1?' · Última sessão':' · Sessão histórica')+'</small><div style="margin:6px 0">'+msg+'</div><small>Leitura isolada do indicador. A decisão global combina vários sinais.</small>';
}
function grafico(a,meses,f27){
 for(const b of $('prazos').querySelectorAll('button'))b.setAttribute('aria-pressed',String(+b.dataset.m===meses));
 const pedido84=$('ret84').checked&&spyDados66?.size;
 const normal=!pedido84&&$('ath69').checked&&a.pico69?.[0]>0;
 const fator=normal?100/a.pico69[0]:1;
 $('nota69').textContent=normal?'100 = máximo histórico ajustado de '+num(a.pico69[0])+' '+a.moeda+' em '+a.pico69[1]+'. Preço, médias e níveis em % do máximo.':a.pico69?'':'Máximo histórico indisponível.';
 let g=normal?a.graf.map((v,i)=>i>=1&&i<=4?v.map(x=>x==null?null:x*fator):v):a.graf, fim=g[0].length-1, inicio=new Date(g[0][fim]+'T00:00:00Z');
 const dia=inicio.getUTCDate();
 inicio.setUTCDate(1);inicio.setUTCMonth(inicio.getUTCMonth()-meses);
 inicio.setUTCDate(Math.min(dia,new Date(Date.UTC(inicio.getUTCFullYear(),inicio.getUTCMonth()+1,0)).getUTCDate()));
 const corte=inicio.toISOString().slice(0,10);
 let ini=meses?Math.max(0,g[0].findIndex(d=>d>=corte)):0;
 let comparar84=false;
 const comuns84=[];
 if(pedido84){
  for(let i=ini;i<=fim;i++){
   if(Number.isFinite(g[1][i])&&g[1][i]>0&&spyDados66.get(g[0][i])>0)comuns84.push(i)
  }
  if(comuns84.length>1){
   comparar84=true;
   const reduzido=ini!==comuns84[0]||fim!==comuns84.at(-1);
   ini=comuns84[0];fim=comuns84.at(-1);
   const acao=Array(g[0].length).fill(null),spy=acao.slice(),base=spyDados66.get(g[0][ini]);
   for(const i of comuns84){
    acao[i]=(g[1][i]/g[1][ini]-1)*100;
    spy[i]=(spyDados66.get(g[0][i])/base-1)*100
   }
   g=[...g,acao,spy];
   $('nota69').textContent='Retorno acumulado desde 0% na primeira sessão comum. Linha tracejada do S&P 500 (ETF SPY). '+(a.moeda!=='USD'?'Cada série na sua moeda, sem conversão cambial. ':'')+(reduzido?'Intervalo limitado às datas comuns.':'')
  }else{
   $('ret84').checked=false;
   $('aviso84').textContent='Faltam sessões comuns com o SPY neste período. Mantém-se o gráfico de preços.';
   return grafico(a,meses,f27)
  }
 }
 for(const id of ['medias','linhas','ath69'])$(id).disabled=comparar84||(id==='ath69'&&!(a.pico69?.[0]>0));
 const n=fim-ini;
 const pt20=x=>x.split('-').reverse().join('/');
 $('intervalo20').textContent=pt20(g[0][ini])+' – '+pt20(g[0][fim])+' · '+(comparar84?comuns84.length:n+1).toLocaleString('pt-PT')+' sessões'+(comparar84?' comuns':!meses?((a.ficheiro25||a.limitado25)&&!a.completo25?' · Arquivo disponível':' · Todo o histórico disponível'):meses===60&&Date.parse(g[0][0])-inicio>7*86400000?' · Histórico disponível inferior a 5 anos':'');
 const nomes=['Data','Fecho ajustado','EMA 20','SMA 50','SMA 200','MACD','Sinal','RSI','%K','%D','Volume M','OBV M','PPO (%)','Momento'];
 if(comparar84)nomes.push(e(a.t)+' (%)','S&P 500 · SPY (%)');
 const preco=comparar84?[14,15]:$('medias').checked?[1,2,3,4]:[1], ind=[[5,6],[7],[8,9],[10],[11],[12],[13]][+$('indicador').value];
 const cor=['#12496c','#cb5900','#087767','#8a42b5'];
 const X=k=>65+(k-ini)*742/Math.max(1,n);
 function plot(id,indices,H){
  const principal=id==='precoGraf', marcar=principal&&!comparar84&&$('linhas').checked;
  const retorno=principal&&comparar84;
  const linhas=marcar?f27.linhas.map(l=>l.map(([x,v])=>[x,v*fator])):[];
  const limites=marcar?[[f27.alvo,'Alvo','#007566'],[a.stop,'Stop','#b02a32']].filter(x=>x[0]!=null):
    indices[0]===7?[[70,'70','#ae4312'],[30,'30','#047065']]:indices[0]===8?[[80,'80','#ae4312'],[20,'20','#047065']]:[5,10,12,13].includes(indices[0])?[[0,'0','#657787']]:[];
  if(principal&&normal){
   for(const item of limites)item[0]*=fator;
   limites.push([100,'Máximo','#566779'])
  }
  const vals=[...indices.flatMap(i=>g[i].slice(ini,fim+1)),...linhas.flat().map(z=>z[1]),...limites.map(z=>z[0])].filter(Number.isFinite);
  const lo=vals.reduce((a,b)=>Math.min(a,b),Infinity),hi=vals.reduce((a,b)=>Math.max(a,b),-Infinity);
  if(!vals.length){$(id).innerHTML='Sem histórico suficiente';return}
  const Y=v=>H-34-(v-lo)/(hi-lo||1)*(H-63);
  let svg=`<svg viewBox="0 0 960 ${H}" style="width:100%;min-width:620px" role="img" aria-label="${nomes[indices[0]]}"><defs><clipPath id="clip${id}"><rect x="65" width="743" height="${H}"/></clipPath></defs>`;
  for(let i=0;i<=4;i++){
   const v=lo+(hi-lo)*i/4;
   svg+=`<path stroke="#dae3e8" d="M65 ${Y(v)}H807"/><text text-anchor="end" x="62" y="${Y(v)+4}">${retorno?Number(v.toFixed(2)).toLocaleString('pt-PT')+'%':num(v)}</text><text x="${X(ini+Math.round(i*n/4))}" y="${H-8}" text-anchor="middle">${g[0][ini+Math.round(i*n/4)]}</text>`;
   if(hi===lo)break
  }
  indices.forEach((j,k)=>{
   const pts=retorno?comuns84.map((i,z)=>(z?"L":"M")+X(i)+" "+Y(g[j][i])).join(" "):g[j].slice(ini,fim+1).map((v,i)=>v==null?'':(j===10?'M'+X(ini+i)+' '+Y(0)+'L':i===0||g[j][ini+i-1]==null?'M':'L')+X(ini+i)+' '+Y(v)).join(' ');
   svg+=`<path fill="none" stroke="${cor[k]}" stroke-width="${k===0?2:1.6}" ${retorno&&k===1?'stroke-dasharray="7 4"':''} d="${pts}"/>`
  });
  for(const line of linhas){
   const pts=line.map(([i,v])=>X(fim+i)+','+Y(v)).join(' ');
   svg+=`<polyline clip-path="url(#clip${id})" points="${pts}" fill="none" stroke="#ac158b" stroke-width="3" stroke-dasharray="7 3"/>`
  }
  let ultimo=-40;
  for(const [v,l,c] of limites.sort((a,b)=>b[0]-a[0])){
   ultimo=Math.max(ultimo+17,Y(v)+4);
   svg+=`<path stroke="${c}" stroke-width="1.6" stroke-dasharray="5 4" d="M65 ${Y(v)}H807"/><text x="815" y="${ultimo}" fill="${c}">${principal?l+' '+num(v)+(normal?'%':' '+a.moeda):l}</text>`
  }
  $(id).innerHTML='<p>'+indices.map((j,k)=>'<b style="color:'+cor[k]+'"> '+(retorno&&k===1?'┄ ':'━ ')+nomes[j]+'</b>').join('　')+'</p><div class=w>'+svg+'<path class=cursor stroke="#608195" stroke-dasharray="3 3" d="M807 20V'+(H-30)+'"/></svg></div>';
  const el=$(id).querySelector('svg');
  if(principal){
   el.onclick=()=>ficha(a);
   if(el.setAttribute){
    el.setAttribute('role','button');el.setAttribute('tabindex','0');
    el.setAttribute('aria-label',retorno?'Retorno acumulado da ação e do S&P 500 · abrir empresa e notícias':'Evolução do preço · abrir empresa e notícias');
   }
  }
  el.onpointerleave=ev=>{if(ev.pointerType==="mouse")ler(fim)};
  el.onpointermove=el.onpointerdown=ev=>{
   const r=el.getBoundingClientRect();ler(ini+Math.round(Math.min(1,Math.max(0,((ev.clientX-r.left)*960/r.width-65)/742))*n))
  };
 }
 function ler(i){
  if(comparar84&&g[14][i]==null)i=comuns84.reduce((x,y)=>Math.abs(y-i)<Math.abs(x-i)?y:x);
  mostrar21(a.graf,i,ind[0]);
  $('leitura').textContent=g[0][i]+'  ·  '+[...preco,...ind].map(j=>j>=14?(j===14?a.t:'SPY')+' '+num(g[j][i])+'%':nomes[j]+' '+num(g[j][i])+(normal&&j<=4?'%':'')).join('  ·  ');
  for(const cur of $('det').querySelectorAll('.cursor'))cur.setAttribute('transform','translate('+(X(i)-807)+' 0)')
 }
 plot('precoGraf',preco,328);plot('indicGraf',ind,185);ler(fim)
}
if(document.addEventListener)document.addEventListener('keydown',ev=>{
 if((ev.key==='Enter'||ev.key===' ')&&ev.target.matches('.analiseVotos,#precoGraf svg')){ev.preventDefault();ev.target.click?ev.target.click():ev.target.onclick()}
});
function normalizarBusca(s){
 return String(s||"").normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').trim().toUpperCase().split(/\\s+/).join(' ')
}
function termoBusca(s){
 const x=normalizarBusca(s);
 return x==='AMSL'||x==='AMSL.AS'?x.replace('AMSL','ASML'):x.replace(/\\.(O|K)$/,'')
}
function corresponde(a,q){
 const simbolo=normalizarBusca(a.t);
 return simbolo.includes(q)||simbolo.replaceAll('-','.').includes(q)||normalizarBusca(a.nome).includes(q)
}
const cacheExt=chave+'.externa.';
function salvarExterna(a){
 if(!a?.externa)return;
 try{
 if(watch.has(a.t)||minhas79.has(a.t))localStorage.setItem(cacheExt+a.t,JSON.stringify({...a,graf:null}));
 else localStorage.removeItem(cacheExt+a.t)
 }catch{avisoLocal()}
}
for(const t of new Set([...watch,...minhas79])){
 if(D.acoes.some(a=>a.t===t))continue;
 try{
  const salvo=JSON.parse(localStorage.getItem(cacheExt+t)||'null');
  if(salvo?.externa&&salvo.t===t&&Array.isArray(salvo.historicoExt)){
    if(!salvo.data||salvo.data<(D.sessao||D.data))Object.assign(salvo,{problema:'Consulta externa antiga · atualizar',decisao:'Sem dados',serie:false,pontos:null,prazo:null,formacao:'Consulta externa antiga',ind:[]});
    D.acoes.push(salvo)
  }
 }catch{}
}
let sequencia=0;
async function consultarYahoo(tipo,q){
 const ctrl=new AbortController(),tempo=setTimeout(()=>ctrl.abort(),45000);
 try{
 const r=await fetch('http://127.0.0.1:8765/'+tipo+'?q='+encodeURIComponent(q),{headers:{'X-Pesquisa':'1'},signal:ctrl.signal,credentials:'omit',redirect:'error'});
 if(!r.ok)throw Error();
 return await r.json()
  }catch{return {indisponivel77:true,erro:'Não foi possível contactar o serviço de pesquisa neste dispositivo.'}}
 finally{clearTimeout(tempo)}
}
async function procurarFora(t){
 const q=$('pesquisaAcoes77').value.trim(),id=++sequencia,box=$('resultadosYahoo');
 if(!t&&q&&D.acoes.some(a=>!a.externa&&(a.t===termoBusca(q)||normalizarBusca(a.nome)===normalizarBusca(q)))){
  box.textContent='';render();$('tit').scrollIntoView();return
 }
 if(!q&&!t){box.textContent='Escreve primeiro um nome ou símbolo.';return}
 if(D.demo){box.textContent='A demonstração utiliza ações fictícias. A consulta externa funciona na versão publicada com o serviço local.';return}
 box.textContent=t?'A analisar '+t+'…':'A consultar o Yahoo Finance…';
 const dados=await consultarYahoo(t?'acao':'procurar',t||q);
 if(id!==sequencia)return;
 box.textContent='';
 if(dados.indisponivel77){
  sugerirAcoes77();
  const aviso=document.createElement('div');
  aviso.textContent='A pesquisa externa requer o serviço local. Consulta a Ajuda ou ';
  const link=document.createElement('a');
  link.href='https://finance.yahoo.com/lookup/?s='+encodeURIComponent(t||q);
  link.target='_blank';link.rel='noopener noreferrer';
  link.textContent='pesquisa no site Yahoo Finance';
  aviso.appendChild(link);box.appendChild(aviso);
  return
 }
 if(dados.erro){box.textContent=dados.erro;return}
 if(t){
  if(dados.t!==t||!dados.externa||!Array.isArray(dados.historicoExt)){box.textContent='Dados inválidos.';return}
  dados.apoio=fracaoCompra(dados.votos);
  const i=D.acoes.findIndex(a=>a.t===t);
  if(i<0)D.acoes.push(dados);else if(D.acoes[i].externa)D.acoes[i]=dados;
  salvarExterna(dados);atualizarAvisos(t);contador();
  $('pesquisaAcoes77').value=t;render();
  box.textContent='Análise de '+t+' · '+dados.data+'. Marca a caixa na tabela para guardar na Watch List.';
  $('tit').scrollIntoView();return
 }
 const vistos=new Set();
 const adicionar=(simbolo,nome,bolsa)=>{
  if(vistos.has(simbolo))return;
  vistos.add(simbolo);
  const b=document.createElement('button');
  b.textContent=[simbolo,nome,bolsa].filter(Boolean).join(' · ');
  b.onclick=()=>{
    if(D.acoes.some(a=>a.t===simbolo&&!a.externa)){
     $('pesquisaAcoes77').value=simbolo;box.textContent='';render();$('tit').scrollIntoView()
    }else procurarFora(simbolo)
  };
  box.appendChild(b)
 };
 for(const a of dados)adicionar(a.t,a.nome,a.bolsa);
 if(!vistos.size)box.textContent='Nenhuma ação encontrada. Tenta o símbolo da bolsa.'
}
$('ajudaTopo').onclick=()=>$('guiaTopo').showModal();
$('fecharBusca').onclick=()=>{sequencia++;$('resultadosYahoo').textContent='';$('pesquisaAcoes77').focus()};
$('buscarYahoo').onclick=()=>procurarFora();
$('pesquisaAcoes77').onkeydown=ev=>{if(ev.key==='Escape')$('fecharBusca').onclick();if(ev.key==='Enter'&&$('pesquisaAcoes77').value.trim()){$('resultadosYahoo').textContent='';$('tit').scrollIntoView()}};
$('pesquisaAcoes77').oninput=()=>{
 sequencia++;
 const box=$('resultadosYahoo');
 box.textContent='';render();
 if(!$('pesquisaAcoes77').value.trim())return;
 if(!linhasCSV.length){box.textContent='Sem resultados no dashboard. Usa o botão Yahoo Finance para pesquisar outras ações.';return}
 sugerirAcoes77()
};
function sugerirAcoes77(){
 const box=$('resultadosYahoo');
 for(const a of linhasCSV.slice(0,5)){
  const b=document.createElement('button');
  b.textContent=a.t+' · '+a.nome;
  b.onclick=()=>{sequencia++;box.textContent='';$('pesquisaAcoes77').value=a.t;render();$('tit').scrollIntoView()};
  box.appendChild(b)
 }
};
const chaveAvisos=chave+'.alteracoes.v1';
const resumoSinal=a=>({t:a.t,data:a.data,decisao:a.decisao,pontos:a.pontos,tendencia:a.tendencia,formacao:a.formacao,
 sinais:a.sinais||a.ind?.map(x=>x[2]),semConsenso:a.media==null||!a.n,versao:a.externa?a.recolha:D.recolha});
function motivoAviso(ant,agora){
 const p=agora.pontos;
 const partes=[];
 if(Number.isFinite(ant.pontos)&&ant.pontos!==p)partes.push('A pontuação passou de '+ant.pontos+' para '+p+'.');
 if(ant.tendencia&&agora.tendencia!==ant.tendencia)partes.push('A tendência passou de '+ant.tendencia.toLowerCase()+' para '+agora.tendencia.toLowerCase()+'.');
 if(ant.formacao&&ant.formacao!==agora.formacao)partes.push('Formação atual: '+agora.formacao+'.');
 const nomes=['EMA 20','PPO','MACD','momento','RSI','estocástico','OBV'];
 const mudancas=nomes.flatMap((nome,i)=>{
  const antes=ant.sinais?.[i],depois=agora.sinais?.[i];
  if(!Number.isFinite(antes)||!Number.isFinite(depois)||antes===depois)return [];
  return [nome+(depois>antes?' melhorou':' piorou')]
 });
 if(mudancas.length&&partes.length<3)partes.push(mudancas.slice(0,2).join(' e ')+'.');
 if(p>=7)partes.push(agora.decisao==='Compra forte'?'O consenso dos analistas confirma a compra forte.':agora.semConsenso?'Faltam dados dos analistas para confirmar a compra forte.':'O consenso dos analistas não confirma a compra forte.');
 else partes.push(p>=3?'O sinal de compra exige pelo menos 3 pontos.':p<=-3?'Com −3 pontos ou menos, o modelo indica venda.':'Entre −2 e 2 pontos, o modelo indica manter.');
 if(!Number.isFinite(ant.pontos))partes.unshift('Pontuação atual: '+p+'.');
 return partes.join(' ')
}
function lerAvisos(){
 try{
 const valor=JSON.parse(localStorage.getItem(chaveAvisos)||'null');
 if(valor?.base&&Array.isArray(valor.pendentes))return valor
 }catch{avisoLocal()}
 return {base:{},pendentes:[]}
}
let caixa=lerAvisos();
caixa.pendentes=caixa.pendentes.filter(n=>!String(n.antes).startsWith('Entrada · '));
for(const item of Object.values(caixa.base))if(item)delete item.entrada;
function avisarMercado(x){
 if(!x)return;
 const f=z=>z.toFixed(2).replace('.',',');
 if(!x.atraso&&(!caixa.diaVix||caixa.diaVix<x.data)){
   if(x.eventos.length)caixa.pendentes.unshift({mercado:true,t:'VIX',nome:'S&P 500',data:x.data,antes:f(x.ant),depois:f(x.v),texto:x.eventos.join(' · ')+'. Variação diária de '+f(x.r)+'%. SMA20 de '+f(x.media)+' pontos.'});
   caixa.diaVix=x.data
 }
}
avisarMercado(D.mercado);

function sinalizar(){
 const n=caixa.pendentes.length;
 $('novoAlerta').hidden=!n;
 $('sino').title=n?'Alterações por ler · '+n:'Sem alterações por ler';
 $('sino').setAttribute?.('aria-label','Mercado e Watch List · '+$('sino').title)
}
function guardarAvisos(){
 try{localStorage.setItem(chaveAvisos,JSON.stringify(caixa))}catch{avisoLocal()}
 sinalizar()
}
function atualizarAvisos(ticker=null){
 const anteriores=new Map(D.rankingAnterior.map(a=>[a.t,a]));
 for(const t of Object.keys(caixa.base))if(!watch.has(t))delete caixa.base[t];
 caixa.pendentes=caixa.pendentes.filter(n=>n.mercado||watch.has(n.t));
 for(const a of D.acoes){
  if(a.cache75||a.problema||(a.externa&&D.sessao&&a.data<D.sessao)||!watch.has(a.t)||(ticker&&ticker!==a.t)||!a.serie||!a.data||!ordem.slice(0,4).includes(a.decisao))continue;
  const atual=resumoSinal(a);
  const previo=anteriores.get(a.t);
  const ant=caixa.base[a.t]||(!ticker&&previo?.data===D.dataAnterior&&a.data===D.sessao&&previo.data<a.data?previo:null);
  if(ant&&(ant.data>a.data||(ant.versao&&atual.versao&&ant.versao>atual.versao)))continue;
  if(ant&&ant.decisao!==atual.decisao&&ordem.slice(0,4).includes(ant.decisao)){
    caixa.pendentes.unshift({t:a.t,nome:a.nome,data:a.data,antes:ant.decisao,depois:a.decisao,texto:motivoAviso(ant,atual)})
  }
  caixa.base[a.t]=atual
 }
 guardarAvisos()
}
function abrirAvisos(){
 const painel=$('listaAvisos');
 painel.textContent=caixa.pendentes.length?'':'Não há notificações por ler.';
 for(const n of caixa.pendentes){
  const item=document.createElement('details'),titulo=document.createElement('summary'),texto=document.createElement('p');
  titulo.textContent=n.t+' · '+n.antes+' → '+n.depois+' · '+n.data.split('-').reverse().join('/');
  texto.textContent=n.nome+' · '+n.texto;
  item.appendChild(titulo);item.appendChild(texto);painel.appendChild(item);
  item.ontoggle=()=>{
   if(!item.open||item.lido)return;
   item.lido=true;
   caixa.pendentes=caixa.pendentes.filter(x=>x!==n);
   titulo.textContent+=' ✓';
   guardarAvisos()
  }
 }
 $('avisosWatch').showModal()
}
const anos68=Object.keys(D.anuais68||{}).sort().reverse();
function completo83(data){
 const d=new Date(data.slice(0,4)+'-12-31T00:00:00Z');
 while(d.getUTCDay()===0||d.getUTCDay()===6)d.setUTCDate(d.getUTCDate()-1);
 return data===d.toISOString().slice(0,10)
}
function seguinte83(ano){
 const r=D.anuais68[ano],ano2=String(+ano+1),s=D.anuais68[ano2];
 const ok=s&&r.fim===s.base&&s.fim===r.ate83;
 const fim=ok?s.fim:'',estado=!s?'Ainda sem dados':!ok?'Sem período comparável':completo83(fim)?'Anual':'Parcial';
 return {ano2,fim,estado,base:ok?s.base:'',fonte:ok?(+ano2<=2025?'Johnbrick123/sp500-data · 2026-12':'Yahoo Finance'):'',valor:t=>ok&&Number.isFinite(r.seg83?.[t])?r.seg83[t]:null}
}
function render68(){
 const ano=$('ano68').value,r=D.anuais68[ano],limite=+$('quant68').value;
 $('h68').textContent='Top '+limite+' · S&P 500 · '+ano;
 $('csv68').textContent='CSV · '+ano;
 $('todos68').title='Exportar as primeiras '+limite+' empresas de cada ano';
 $('csv68').title='Exportar as primeiras '+limite+' empresas de '+ano;
 const pt=d=>d.split('-').reverse().join('/');
 const parcial=!completo83(r.fim),seg=seguinte83(ano);
 $('anoX83').innerHTML='Retorno '+ano+' (%)'+(parcial?'<small>Parcial</small>':'');
 $('anoY83').innerHTML='Retorno '+seg.ano2+' (%)'+(seg.estado==='Anual'?'':'<small>'+seg.estado+'</small>');
 $('estado68').innerHTML='<b>'+ano+' · '+(parcial?'Acumulado até '+pt(r.fim):'Retorno anual')+'</b> · '+pt(r.base)+' a '+pt(r.fim)+'<br>'+r.n+' de '+r.total+' empresas com os dois fechos ajustados · '+(r.total-r.n)+' excluídas.<br>'+e(r.fonte)+(D.demo?' · Histórico real, separado da simulação.':'');
 const n83=r.top.slice(0,limite).filter(([t])=>seg.valor(t)!=null).length;
 $('estado68').innerHTML+='<br><b>'+seg.ano2+' · '+seg.estado+'</b>'+(seg.fim?' até '+pt(seg.fim)+' · '+n83+' de '+limite+' com retorno.':'')+' A ordem segue '+ano+'. O traço indica retorno indisponível.';
 $('dados68').innerHTML=r.top.slice(0,limite).map(([t,n,x],i)=>'<tr><td>'+(i+1)+'</td><td>'+e(n)+'</td><td>'+e(t)+'</td><td>'+pct(x)+'</td><td>'+pct(seg.valor(t))+'</td></tr>').join('');
 $('lista68').scrollTop=0
}
$('ano68').innerHTML=anos68.map(a=>'<option>'+a+'</option>').join('');
$('quant68').innerHTML=Array.from({length:50},(_,i)=>'<option>'+(i+1)+'</option>').join('');
$('quant68').value='20';
$('ano68').onchange=$('quant68').onchange=render68;
$('anoTop68').onclick=()=>{render68();$('lista68').showModal();$('lista68').scrollTop=0};
$('sair68').onclick=()=>$('lista68').close();
function csv68(todos){
 const anos=todos?anos68:[$('ano68').value];
 const linhas=[['Ano','Posição','Empresa','Símbolo','Retorno total (%)','Fecho inicial','Fecho final','Empresas avaliadas','Empresas no índice','Fonte','Ano seguinte','Retorno ano seguinte (%)','Estado ano seguinte','Fecho inicial seguinte','Fecho final seguinte','Fonte ano seguinte']];
 for(const ano of anos){
  const r=D.anuais68[ano],seg=seguinte83(ano);
  r.top.slice(0,+$('quant68').value).forEach(([t,n,x],i)=>linhas.push([ano,i+1,n,t,x.toFixed(6).replace('.',','),r.base,r.fim,r.n,r.total,r.fonte,seg.ano2,seg.valor(t)==null?'':seg.valor(t).toFixed(6).replace('.',','),seg.fim&&seg.valor(t)==null?'Sem fechos comparáveis':seg.estado,seg.base,seg.fim,seg.fonte]))
 }
 const quote=v=>{let s=String(v);if(/^[=+@-]/.test(s)&&!(/^-?[0-9]+,[0-9]+$/.test(s)))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob(['\\ufeff'+linhas.map(row=>row.map(quote).join(';')).join('\\r\\n')],{type:'text/csv;charset=utf-8'}));
 link.download='SP500_Top'+$('quant68').value+'_'+(todos?'2000_'+anos68[0]:anos[0])+'.csv';document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),60000)
}
$('csv68').onclick=()=>csv68(false);
$('todos68').onclick=()=>csv68(true);
let ativa66=false,escolha66=[],prazo66=3,token66=0;
function marcar66(r,t){
 if(!ativa66)return;
 const b=document.createElement('button');
 b.className='pick66';b.dataset.pick=t;
 b.onclick=ev=>{
  ev.stopPropagation();
  if(escolha66.includes(t))escolha66=escolha66.filter(x=>x!==t);
  else if(escolha66.length<5)escolha66.push(t);
  painel66()
 };
 r.cells[2].append(b);pintar66(b)
}
function pintar66(b){
 const t=b.dataset.pick,ativo=escolha66.includes(t);
 b.setAttribute('aria-pressed',String(ativo));b.disabled=!ativo&&escolha66.length>=5;
 b.textContent=ativo?'✓ Retirar':'+ Escolher';b.setAttribute('aria-label',b.textContent+' '+t)
}
function painel66(){
 $('quant66').textContent='Escolhe 2 a 5 ações · '+escolha66.length+'/5';
 $('ver66').disabled=escolha66.length<2;
 $('pares66').replaceChildren();
 for(const t of escolha66){
  const b=document.createElement('button');b.textContent=t+' ×';
  b.onclick=()=>{escolha66=escolha66.filter(x=>x!==t);painel66()};$('pares66').append(b)
 }
 $('tab').querySelectorAll('.pick66').forEach(pintar66)
}
$('modo66').onclick=()=>{
 ativa66=!ativa66;escolha66=[];$('faixa66').hidden=!ativa66;
 $('modo66').setAttribute('aria-pressed',String(ativa66));$('modo66').textContent=ativa66?'Terminar comparação':'Comparar ações';
 if(ativa66)$('tab').querySelectorAll('tbody tr').forEach(r=>marcar66(r,r.dataset.t));
 else $('tab').querySelectorAll('.pick66').forEach(b=>b.remove());
 painel66()
};
$('sair66').onclick=()=>$('modo66').click();
$('fecha66').onclick=()=>$('duelo66').close();
$('duelo66').onclose=()=>{token66++};
const par66=()=>escolha66.map(t=>D.acoes.find(a=>a.t===t));
function resumo66(par){
 const nomes=par.map(a=>e(a.t)),mesma=!!par[0].data&&par.every(a=>a.serie&&a.data===par[0].data);
 const vs={},linhas=[];
 const pt=x=>num(x)+'%',delta=x=>(x>0?'+':'')+pt(x);
 function linha(id,nome,ler,fmt=num,sentido=1,ok=true){
  const v=par.map(ler),validos=mesma&&ok&&sentido&&v.every(Number.isFinite);
  const vals=validos?v.map(x=>Math.round(x*100)*sentido):[];
  const best=Math.max(...vals);
  const win=!validos?null:vals.indexOf(best)===vals.lastIndexOf(best)?vals.indexOf(best):-1;
  const txt=v.map((x,i)=>x==null?'—':fmt(x,par[i]));
  vs[id]={win,nome,txt};
  linhas.push('<tr><td>'+nome+'</td>'+txt.map((x,i)=>'<td'+(win===i?' class="bom66"':'')+'>'+x+'</td>').join('')+'</tr>')
 }
 const moeda=(x,a)=>num(x)+' '+e(a.moeda);
 linha('dec','Decisão',a=>a.parcial76?'Análise parcial':a.decisao,e,0);
 linha('tec','Análise técnica',estadoAcao,x=>x+'/9');
 linha('sol','Solidez financeira',a=>a.fscore,(x,a)=>String(x).replace('.',',')+'/9'+(a.piotro?.n===9?'':'*'),1,par.every(a=>a.piotro?.n===9));
 linha('apo','Analistas favoráveis',a=>a.apoio==null?null:100*a.apoio,(x,a)=>pt(x)+' · '+(a.votos[0]+a.votos[1])+'/'+a.votos.reduce((p,q)=>p+q,0));
 linha('pre','Preço',a=>a.preco,moeda,0);
 linha('alv','Alvo técnico',a=>a.alvo,(x,a)=>moeda(x,a)+'<small>'+e(a.origem)+'</small>',0);
 linha('pot','Potencial técnico',a=>a.potencial,delta);
 linha('cons','Alvo dos analistas',a=>a.alvoA,moeda,0);
 linha('up','Potencial dos analistas',a=>a.upsideAnalistas,delta);
 linha('gr','Ganho/risco',a=>a.rr);
 linha('atr','ATR 14 relativo',a=>a.atrPct,pt,-1);
 for(const k of ['m1','m3','m6','a1','a3','a5'])linha(k,'Retorno a '+prazos15[k],a=>valor15(a,k),delta);
 linha('fr','Força relativa 3M',a=>a.fr3,x=>num(x)+' p.p.');
 linha('max','Distância ao máximo 52S',a=>a.dist52,pt,0);
 $('linhas66').style.setProperty('--tam67',(par.length*118+158)+'px');
 $('linhas66').scrollLeft=0;
 $('linhas66').innerHTML='<table><thead><tr><th>Indicador</th>'+nomes.map(t=>'<th>'+t+'</th>').join('')+'</tr></thead><tbody>'+linhas.join('')+'</tbody></table>';
 function resultado(keys,min,dif){
  const usados=keys.filter(k=>vs[k].win!==null);
  if(!mesma||usados.length<min)return 'Inconclusivo';
  const pontos=nomes.map((_,i)=>usados.filter(k=>vs[k].win===i).length);
  const [p,q]=[...pontos].sort((a,b)=>b-a);
  if(p===q)return 'Empate';
  if(p-q<dif||p<2)return 'Sem vantagem clara';
  const i=pontos.indexOf(p);
  return 'Vantagem de '+nomes[i]+' · '+p+' de '+usados.length+' critérios'
 }
 const keys=['tec','sol','apo','gr','atr'];
 const termos={tec:'análise técnica',sol:'solidez financeira',apo:'apoio dos analistas',gr:'ganho/risco',atr:'menor ATR relativo'};
 const razoes=nomes.map((t,i)=>{
  const melhores=keys.filter(k=>vs[k].win===i).map(k=>termos[k]+' ('+vs[k].txt[i]+')');
  return melhores.length?'<p><b>'+t+'</b> lidera em '+melhores.join(', ')+'.</p>':''
 }).join('');
 const extra=['pot','up'].map(k=>{const j=vs[k].win;return j>=0&&j!=null?'<p>'+vs[k].nome+' mais elevado em <b>'+nomes[j]+'</b> ('+vs[k].txt[j]+').</p>':''}).join('');
 const missing=keys.filter(k=>vs[k].win==null).map(k=>termos[k]);
 $('texto66').innerHTML='<strong>'+resultado(keys,4,2)+'</strong>'+
 (mesma?razoes+extra+(missing.length?'<small>Critérios excluídos por falta de dados completos · '+missing.join(', ')+'.</small>':''):'<p>A comparação exige sinais válidos e a mesma data de fecho para todas as ações.</p>')+
 '<p><b>1–3 meses</b> · '+resultado(['tec','m1','m3'],3,1)+'<br><b>3–12 meses</b> · '+resultado(['m6','a1','apo'],3,1)+'<br><b>Mais de 12 meses</b> · Inconclusivo. É necessário analisar lucros, dívida e avaliação ao longo de vários anos.</p>'+
 '<small>A comparação é descritiva. Um alvo superior não garante maior retorno.</small>';
 $('info66').textContent=(D.demo?'Demonstração com dados fictícios · ':'')+par.map(a=>a.nome+' ('+a.t+', '+(a.data||'sem data')+')').join(' · ')
}
const memo66=new WeakMap();
async function serie66(a,m){
 if(!a.serie&&!a.parcial76)throw Error('Sem série válida para '+a.t);
 let c=memo66.get(a);
 if(!c){
  c={...a};memo66.set(a,c)
 }
 if(!Array.isArray(c.graf)){
  if(a.ficheiro25){
   if(!c.fetch66)c.fetch66=ficheiro25(a.ficheiro25).finally(()=>delete c.fetch66);
   const raw=await c.fetch66;
   if(raw[0].at(-1)!==a.data)throw Error('Sessões incompatíveis');
   c.curto25=raw;prepararGrafico(c,...raw)
  }else historico(c)
 }
 if(!Array.isArray(c.graf))throw Error('Histórico indisponível');
 if((!m||m>24)&&(c.ficheiro25||c.limitado25)){
  try{await ampliar25(c,m)}catch{c.parcial66=true}
 }
 return {dados:new Map(c.graf[0].map((d,i)=>[d,c.graf[1][i]])),parcial:c.parcial66&&!c.completo25&&(!m||m>24)}
}
let spyDados66;
async function grafico66(){
 const id=++token66,par=par66(),m=prazo66,box=$('graf66'),ref=$('ref66').checked,norm=$('norm67').checked;
 $('jpg67').disabled=$('pdf67').disabled=true;
 $('modoGraf69').textContent=norm?'· % do máximo histórico':'· base 100';
 $('normNota').textContent=norm?'100 = máximo intradiário ajustado de cada ativo em todo o histórico disponível. 80 = 20% abaixo do máximo. O período só muda o intervalo visível.':'';

 box.textContent='A carregar as séries…';
 $('ctrl66').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.m===m)));
 try{
 const series=await Promise.all(par.map(a=>serie66(a,m)));
 const nomes=par.map(a=>a.t),cores=['#007469','#8240a5','#c0520c','#245cbd','#bf2853'].slice(0,par.length);
 let notas=[];
 if(ref){
  try{
   if(!spyDados66)spyDados66=new Map(D.spy66?await ficheiro25(D.spy66):JSON.parse($('spy66').textContent));
   if(spyDados66.size&&(!norm||D.spyPico69?.[0]>0)){series.push({dados:spyDados66});nomes.push('SPY');cores.push('#596a79')}else throw Error()
  }catch{notas.push('SPY indisponível.')}
 }
 if(id!==token66)return;
 const ds=[...series[0].dados.keys()].filter(d=>series.every(s=>s.dados.get(d)>0));
 if(ds.length<2)throw Error();
 const fim=ds.at(-1),dt=new Date(fim+'T00:00:00Z'),dia=dt.getUTCDate();
 dt.setUTCDate(1);dt.setUTCMonth(dt.getUTCMonth()-m);dt.setUTCDate(Math.min(dia,new Date(Date.UTC(dt.getUTCFullYear(),dt.getUTCMonth()+1,0)).getUTCDate()));
 const base=dt.toISOString().slice(0,10);
 if(m&&ds[0]>base)notas.push('Histórico comum mais curto do que o período pedido.');
 const datas=m?ds.slice(Math.max(0,ds.findLastIndex(d=>d<=base))):ds;
 if(datas.length<2)throw Error();
 const picos=par.map(a=>a.pico69).concat([D.spyPico69]);
 if(norm){
  const faltam=nomes.filter((t,i)=>!(picos[i]?.[0]>0)||datas.some(d=>series[i].dados.get(d)>picos[i][0]*1.0001));
  if(faltam.length){box.textContent='Máximo histórico indisponível para '+faltam.join(', ')+'. Desmarca a normalização para ver a evolução em base 100.';return}
  notas.push('Máximos · '+nomes.map((t,i)=>t+' '+num(picos[i][0])+' '+(par[i]?.moeda||'USD')+' ('+picos[i][1]+')').join(' · '))
 }
 const vals=series.map((s,j)=>datas.map(d=>100*s.dados.get(d)/(norm?picos[j][0]:s.dados.get(datas[0]))));
 if(series.some(s=>s.parcial))notas.push('Usou-se o histórico local disponível.');
 const w=box.clientWidth<550?380:820,h=215,n=datas.length;
 let lo=100,hi=100;
 for(const v of vals)for(const x of v){lo=Math.min(lo,x);hi=Math.max(hi,x)}
 const passo=Math.max(1,(hi-lo)/4),x=i=>55+(w-68)*i/(n-1),y=z=>180-162*(z-lo)/(4*passo);
 let svg='';
 for(let i=0;i<=4;i++){
  const v=lo+passo*i;
  svg+='<path stroke="#d4e2ea" d="M55 '+y(v)+'H'+(w-13)+'"/><text x="50" y="'+(y(v)+4)+'" text-anchor="end">'+v.toLocaleString('pt-PT',{maximumFractionDigits:1})+'</text>'
 }
 svg+='<path stroke="#738a9a" stroke-dasharray="4 4" d="M55 '+y(100)+'H'+(w-13)+'"/>';
 vals.forEach((v,j)=>{svg+='<polyline fill="none" stroke="'+cores[j]+'" stroke-width="2" points="'+v.map((p,i)=>x(i).toFixed(2)+','+y(p).toFixed(2)).join(' ')+'"/>'});
 const date=d=>d.split('-').reverse().join('/');
 svg+='<text x="55" y="205">'+date(datas[0])+'</text><text text-anchor="end" x="'+(w-13)+'" y="205">'+date(fim)+'</text><path id="cursor66" stroke="#a7b2bf"/>';
 box.innerHTML='<div id="leg66"></div><svg role="img" aria-label="Evolução em base 100" viewBox="0 0 '+w+' '+h+'" font-size="12" fill="#344e61">'+svg+'</svg><small>'+n+' sessões comuns · Fechos ajustados nas moedas locais, sem conversão cambial. '+notas.join(' ')+'</small>';
 function ler(i){
  $('cursor66').setAttribute('d','M'+x(i)+' 14V180');
  $('leg66').innerHTML=date(datas[i])+vals.map((v,j)=>'<span style="color:'+cores[j]+'">'+e(nomes[j])+' '+num(v[i])+(norm?'% · '+num(Math.max(0,100-v[i]))+'% abaixo':' ('+(v[i]>=100?'+':'')+num(v[i]-100)+'%)')+'</span>').join('')
 }
 const el=box.querySelector('svg');el.onpointermove=ev=>{const r=el.getBoundingClientRect();ler(Math.max(0,Math.min(n-1,Math.round(((ev.clientX-r.left)*w/r.width-55)/(w-68)*(n-1)))))};
 el.onpointerleave=()=>ler(n-1);ler(n-1);box.final67=()=>ler(n-1)
 }catch{if(id===token66)box.textContent='Sem histórico comum suficiente. Seleciona outro período ou tenta novamente.'}finally{if(id===token66)$('jpg67').disabled=$('pdf67').disabled=false}
}
for(const [m,k] of [[1,'1M'],[3,'3M'],[6,'6M'],[12,'1A'],[36,'3A'],[60,'5A'],[0,'Máx.']]){
 const b=document.createElement('button');b.textContent=k;b.dataset.m=m;b.onclick=()=>{prazo66=m;grafico66()};$('ctrl66').insertBefore(b,$('ref66').parentElement)
}
$('ref66').onchange=$('norm67').onchange=grafico66;
function pdf67(jpg,w,h){
 const chunks=[],offset=[0],encoder=new TextEncoder();let size=0;
 const put=x=>{const b=typeof x==='string'?encoder.encode(x):x;chunks.push(b);size+=b.length};
 const obj=(n,str)=>{offset[n]=size;put(n+' 0 obj\\n'+str+'\\nendobj\\n')};
 put('%PDF-1.4\\n');
 obj(1,'<< /Type /Catalog /Pages 2 0 R >>');
 obj(2,'<< /Type /Pages /Kids [3 0 R] /Count 1 >>');
 const height=Math.round(h*595/w);
 obj(3,'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 '+height+'] /Resources << /XObject << /Img 4 0 R >> >> /Contents 5 0 R >>');
 offset[4]=size;put('4 0 obj\\n<< /Type /XObject /Subtype /Image /Width '+w+' /Height '+h+' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length '+jpg.length+' >>\\nstream\\n');
 put(jpg);put('\\nendstream\\nendobj\\n');
 const ops='q 595 0 0 '+height+' 0 0 cm /Img Do Q';
 obj(5,'<< /Length '+ops.length+' >>\\nstream\\n'+ops+'\\nendstream');
 const start=size;
 put('xref\\n0 6\\n0000000000 65535 f \\n');
 for(const x of offset.slice(1))put(String(x).padStart(10,'0')+' 00000 n \\n');
 put('trailer\\n<< /Size 6 /Root 1 0 R >>\\nstartxref\\n'+start+'\\n%%EOF');
 return new Blob(chunks,{type:'application/pdf'})
}
async function exportar67(pdf){
 const cv=document.createElement('canvas'),ctx=cv.getContext('2d'),W=1100;
 const tasks=[],ink='#15374c',green='#00695d';
 const nome='Comparacao_'+escolha66.join('_').replace(/[^a-z0-9_.-]/gi,'_')+'_'+$('ctrl66').querySelector('[aria-pressed=true]').textContent.replace('.','');
 const font=(s,b)=>(b?'bold ':'')+s+'px Arial, sans-serif';
 function wrap(txt,w,s,b){
  ctx.font=font(s,b);const lines=[];
  for(const p of txt.split('\\n')){
   let row='';
   for(const word of p.trim().split(/\\s+/)){
    if(row&&ctx.measureText(row+' '+word).width>w){lines.push(row);row=''}
    row+=(row?' ':'')+word
   }
   if(row)lines.push(row)
  }return lines
 }
 function rect(x,y,w,h,c){tasks.push(()=>{ctx.fillStyle=c;ctx.fillRect(x,y,w,h)})}
 function write(t,x,y,s=16,b=false,c=ink,w=1020){
  tasks.push(()=>{ctx.font=font(s,b);ctx.fillStyle=c;ctx.fillText(t,x,y,w)})
 }
 let y=47;
 rect(0,0,W,78,ink);write($('titulo66').textContent,40,y,27,true,'white');y=107;
 function para(t,s=16,b=false,c=ink){
  for(const l of wrap(t,1010,s,b)){write(l,40,y,s,b,c);y+=s+5}y+=5
 }
 para($('info66').textContent,15);y+=5;
 for(const el of $('texto66').children)para(el.innerText,el.tagName==='STRONG'?22:16,el.tagName==='STRONG',el.tagName==='STRONG'?green:ink);
 y+=9;
 para('Evolução · '+$('ctrl66').querySelector('[aria-pressed=true]').textContent+($('norm67').checked?' · Percentagem do máximo histórico':' · Base 100'),20,true,green);
 if($('normNota').textContent)para($('normNota').textContent,15);
 const svg=$('graf66').querySelector('svg');
 let img=null,src;
 if(svg){
  $('graf66').final67();
  let x=40;
  for(const el of $('leg66').querySelectorAll('span')){
   if(x+335>1070){x=40;y+=23}
   write(el.textContent,x,y,16,true,el.style.color,321);x+=338
  }
  y+=12;
  const copy=svg.cloneNode(true);
  copy.setAttribute('xmlns','http://www.w3.org/2000/svg');
  copy.querySelector('#cursor66')?.remove();
  const height=Math.round(1020*215/copy.viewBox.baseVal.width),top=y;
  copy.setAttribute('width',1836);copy.setAttribute('height',Math.round(height*1.8));
  img=new Image();src=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(copy)],{type:'image/svg+xml'}));img.src=src;
  tasks.push(()=>ctx.drawImage(img,40,top,1020,height));y+=height+14;
  para($('graf66').querySelector('small').textContent,14)
 }else para($('graf66').innerText);
 y+=4;
 const width=790/escolha66.length;
 for(const [i,tr] of [...$('linhas66').querySelectorAll('tr')].entries()){
  const rows=[...tr.cells].map((td,k)=>wrap(td.innerText,(k?width:230)-16,15,true));
  const hh=13+Math.max(...rows.map(row=>row.length))*19;
  rect(40,y,1020,hh,i?(i%2?'#eff5f7':'#ffffff'):ink);
  rows.forEach((row,k)=>{
   const x=k?270+(k-1)*width:40,win=tr.cells[k].classList.contains('bom66');
   if(win)rect(x,y,width,hh,'#d6f2e8');
   row.forEach((line,j)=>write(line,x+8,y+21+19*j,15,!i||win||!k,!i?'#ffffff':win?green:ink,(k?width:230)-16))
  });
  y+=hh
 }
 y+=25;para('Verde · Valor mais favorável da linha.   * Estimativa parcial.   — Dados indisponíveis.',14);
 para($('miolo66').querySelector('details p').textContent,14);
 para($('miolo66').querySelector('details p+p').textContent,14);
 try{
  if(img)await img.decode();
  cv.width=W*2;cv.height=Math.ceil(y+18)*2;ctx.scale(2,2);ctx.fillStyle='white';ctx.fillRect(0,0,W,y+18);
  tasks.forEach(f=>f());
  const jpg=await new Promise(resolve=>cv.toBlob(resolve,'image/jpeg',.95));
  if(!jpg)throw Error();
  const out=pdf?pdf67(new Uint8Array(await jpg.arrayBuffer()),cv.width,cv.height):jpg;
  const link=document.createElement('a');link.href=URL.createObjectURL(out);link.download=nome+(pdf?'.pdf':'.jpg');
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),60000)
 }finally{if(src)URL.revokeObjectURL(src)}
}
for(const id of ['jpg67','pdf67'])$(id).onclick=()=>exportar67(id==='pdf67').catch(()=>alert('Não foi possível exportar. Tenta novamente num navegador atualizado.'));

$('ver66').onclick=()=>{
 const par=par66();if(par.length<2||par.length>5||par.some(a=>!a))return;
 $('titulo66').textContent=escolha66.join('  ×  ');resumo66(par);
 $('duelo66').showModal();$('duelo66').scrollTop=0;grafico66()
};

$('sino').onclick=abrirAvisos;
$('avisosWatch').onclose=()=>{$('listaAvisos').textContent=''};
atualizarAvisos();
contador();
$('pesquisaAcoes77').value='';modo=D.pedido||'minhas79';filtrar();</script>"""

def comparar_ytd(setor, spy):
    """Fechos ajustados desde a última sessão do ano anterior até à última sessão comum."""
    vazio=(None,None,None)
    if setor is None or spy is None or setor.empty or spy.empty: return vazio
    def fechos(df):
        return pd.Series(df.Close.to_numpy(),index=df.index.tz_localize(None).normalize()).dropna().sort_index()
    base=fechos(spy)
    if base.empty: return vazio
    ano=base.index[-1].year
    anterior=base[base.index.year==ano-1]
    if anterior.empty: return vazio
    inicio=anterior.index[-1]
    serie=fechos(setor)
    comuns=base.index.intersection(serie.index)
    if inicio not in comuns or not len(comuns) or comuns.max().year!=ano: return vazio
    fim=comuns.max()
    if min(serie[inicio],base[inicio])<=0: return vazio
    def retorno(c): return round(100*(float(c[fim])/float(c[inicio])-1),2)
    return retorno(serie),retorno(base),str(fim.date())

def recuperar_sessao(html, data):
    # Ler apenas JSON, sem executar o conteúdo da página anterior.
    dec = json.JSONDecoder()
    resumo = dec.raw_decode(html.split("<script>const D=",1)[1])[0]
    if bool(resumo.get('ampliado'))!=AMPLIAR or resumo.get("demo") is not False:
        return []
    bloco = dec.raw_decode(html.split("<script>Object.assign(D,",1)[1])[0]
    if bloco.get("dataAnterior") == data and bloco.get("rankingAnterior"):
        return bloco["rankingAnterior"]
    linhas = [a for a in bloco["acoes"] if a.get("serie")]
    if not linhas or sum(a.get("data")==data for a in linhas)<=len(linhas)/2:
        return []
    campos=("t","setor","data","decisao","prazo","votos","potencial","rrReal","ajustado","pontos","tendencia","formacao")
    return [dict({k:a.get(k) for k in campos},sinais=[v[2] for v in a.get("ind",[])]) for a in linhas]

def comparar_sessoes(out, px, acoes):
    ref=px.get("SPY")
    if ref is None or len(ref)<2:
        return None,None,[]
    anterior,hoje=[str(d.date()) for d in ref.index[-2:]]
    if DEMO:
        registos=[]
        for a in acoes:
            d=px[a["t"]].iloc[:-1]
            if len(d)<MIN_SESSOES: continue
            b=analisar(d)
            if not b.get("serie"):continue
            dec=b["tecnica"]
            if dec=="Compra forte" and not ((a.get("media") or 9)<=2 and (a.get("n") or 0)>=10):
                dec="Compra"
            pot=round(100*(b["alvo"]/b["preco"]-1),2) if b["alvo"] and b["preco"] else None
            registos.append(dict(t=a["t"],setor=a["setor"],data=b["data"],decisao=dec,
                                 pontos=b["pontos"],tendencia=b["tendencia"],formacao=b["formacao"],sinais=[v[2] for v in b["ind"]],prazo=b["prazo"],votos=a.get("votos"),rrReal=b.get("rrReal"),ajustado=round(pot/b["atrPct"],2) if pot is not None and b.get("atrPct") else None,potencial=pot))
        return hoje,anterior,registos
    try:
        if os.getenv("GITHUB_ACTIONS")=="true" and not out.exists():
            repo=os.environ["GITHUB_REPOSITORY"]
            owner,project=repo.split("/")
            url=f"https://{owner.lower()}.github.io/{project}/?ranking={int(time.time())}"
            req=urllib.request.Request(url,headers={"User-Agent":"Dashboard-SP500/1.0"})
            with urllib.request.urlopen(req,timeout=10) as resposta:
                html=resposta.read(32*1024*1024).decode("utf-8",errors="ignore")
        else:
            html=out.read_text(encoding="utf-8")
        registos=recuperar_sessao(html,anterior)
        print("Referência do ranking:",anterior,len(registos),"ações")
        return hoje,anterior,registos
    except Exception as exc:
        print("Sem ranking anterior válido:",type(exc).__name__)
        return hoje,anterior,[]

def consultar_acao(t):
    import yfinance as yf
    import re
    empresa=yf.Ticker(t)
    d=externo15(empresa,t,True)
    d=d[["Close","High","Low","Volume"]].replace([np.inf,-np.inf],np.nan).dropna().sort_index()
    d=d[~d.index.duplicated(keep="last")]
    d=fechar(d,t)
    if d is None or d.empty or d.Close.iloc[-1]<=0: raise ValueError("Sem cotações válidas")
    try: i=empresa.info or {}
    except Exception: i={}
    try: meta=empresa.history_metadata or {}
    except Exception: meta={}
    if (i.get("quoteType") or meta.get("instrumentType") or "EQUITY")!="EQUITY":
        raise ValueError("Escolhe uma ação")
    mapa={"Technology":"Information Technology","Healthcare":"Health Care","Financial Services":"Financials",
          "Consumer Cyclical":"Consumer Discretionary","Consumer Defensive":"Consumer Staples","Basic Materials":"Materials"}
    setor=mapa.get(i.get("sector"),i.get("sector"))
    moeda=i.get("currency") or meta.get("currency") or "—"
    if not re.fullmatch(r"[a-zA-Z]{3,5}",moeda): moeda="—"
    a=dict(t=t,nome=i.get("longName") or i.get("shortName") or meta.get("longName") or t,
           setor=setor if setor in ETF else "Outro",moeda=moeda,lista=False,indice=False,indices=[],externa=True,recolha=int(time.time()),
           votos=None,anterior=None,fin=resumo_financeiro(i,setor),avaliacao="Sem dados",
           data=str(d.index[-1].date()),preco=round(float(d.Close.iloc[-1]),4),
           decisao="Sem dados",formacao=f"Histórico curto ({len(d)}/{MIN_SESSOES})",linhas=[],stop=None)
    a.update(medidas(d))
    a.update(volume_sessao(d,t))
    for k,c in (("media","recommendationMean"),("n","numberOfAnalystOpinions"),("alvoA","targetMeanPrice")):
        a[k]=positivo(i.get(c))
    try:
        votos=empresa.get_recommendations()
        a.update(votos=contar_opinioes(votos),anterior=contar_opinioes(votos,"-1m"))
    except Exception: pass
    valor,divisa,fonte=obter_capital(i,empresa,moeda)
    a.update(capUSD=valor if divisa=="USD" else None,fonteCap=fonte if divisa=="USD" else "Conversão em USD indisponível")
    a["capGrupo"]=dimensao(a["capUSD"])
    try:
        spy=externo15(yf.Ticker("SPY"),"SPY")
    except Exception: spy=None
    etf=ETF.get(setor)
    try: referencia=externo15(yf.Ticker(etf),etf) if etf else None
    except Exception:referencia=None
    a.update(etf15=etf,ret15=retornos15(d.Close,serie15(spy,"SPY"),serie15(referencia,etf)))
    longo=d; d=tecnico15(d)
    a.update(adicionais14(d,spy))
    problema=validar_sessao(t,d,{"US":spy.index[-1]} if spy is not None else {})
    sinal=analisar(d) if not problema else {}
    if not problema and not sinal.get("serie"):problema="Indicadores indefinidos"
    if problema:a.update(problema=problema,formacao=problema)
    if not problema:
        a.update(sinal)
        a["decisao"]=a["tecnica"]
        if a["decisao"]=="Compra forte" and not ((a["media"] or 9)<=2 and (a["n"] or 0)>=10):
            a["decisao"]="Compra"
        if a["alvo"] and a["preco"]>0:
            a["potencial"]=round(100*(a["alvo"]/a["preco"]-1),2)
            if a.get("atrPct"): a["ajustado"]=round(a["potencial"]/a["atrPct"],2)
    elif problema.startswith("Histórico curto") and len(d)>=2:
        parcial76(a,d)
    else:
        a.update(ind=[],graf=dados_graf25(d))
    if a["alvoA"] and a["preco"]>0 and moeda not in ("GBp","GBX","—"):
        u=100*(a["alvoA"]/a["preco"]-1)
        a.update(upsideAnalistas=round(u,2),avaliacao="Subvalorizada" if u>=15 else "Sobrevalorizada" if u<=-15 else "Valor justo")
    if moeda in ("GBp","GBX","—"):a["alvoA"]=None
    a["ytd"]=a["ret15"].get("ytd",[None])[0]
    a.update(qualidade18(empresa,i))
    a["pico69"]=pico69(longo)
    a["historicoExt"]=a.pop("graf")
    a["historicoExt"].append(passado20(longo,t,a["historicoExt"]))
    return a

def pesquisa_local():
    import re
    from http.server import BaseHTTPRequestHandler,HTTPServer
    from urllib.parse import urlsplit,parse_qs
    import yfinance as yf
    porta=8765
    host=f"127.0.0.1:{porta}"
    origem="https://luismig29.github.io"
    class Pesquisa(BaseHTTPRequestHandler):
        def permitida(self):
            return self.headers.get("Host")==host and self.headers.get("Origin") in (origem,"http://"+host)
        def responder(self,obj):
            corpo=json.dumps(obj,allow_nan=False,default=float).encode()
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin",self.headers["Origin"])
            self.send_header("Access-Control-Allow-Private-Network","true")
            self.send_header("Access-Control-Allow-Headers","X-Pesquisa")
            self.send_header("Access-Control-Allow-Methods","GET, OPTIONS")
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        def do_OPTIONS(self):
            if self.permitida(): self.responder({})
            else: self.send_error(403)
        def do_GET(self):
            if not self.permitida() or self.headers.get("X-Pesquisa")!="1":
                self.send_error(403);return
            url=urlsplit(self.path)
            q=parse_qs(url.query).get("q",[""])[0].strip()
            try:
                if url.path=="/procurar" and 1<=len(q)<=100:
                    opcoes=yf.Search(q,max_results=12,news_count=0,lists_count=0,timeout=10).quotes
                    resp=[dict(t=r["symbol"],nome=r.get("longname") or r.get("shortname") or r["symbol"],bolsa=r.get("exchDisp") or r.get("exchange") or "")
                          for r in opcoes if r.get("quoteType")=="EQUITY" and re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,24}",r.get("symbol",""))]
                elif url.path=="/historico" and re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,24}",q):
                    resp=maximo25(q)
                elif url.path=="/acao" and re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,24}",q):
                    resp=consultar_acao(q)
                else: resp={"erro":"Indica um nome ou símbolo válido."}
                self.responder(resp)
            except Exception as exc:
                print("Consulta indisponível:",type(exc).__name__)
                self.responder({"erro":"Não foi possível consultar esta ação. Confirma o símbolo ou tenta novamente mais tarde."})
    with HTTPServer(("127.0.0.1",porta),Pesquisa) as srv:
        print("Pesquisa ativa para "+origem+"/dashboard-sp500/ · Ctrl+C para terminar.",flush=True)
        srv.serve_forever()




def pontos_mercado(s,v,n,x):
    # Comparar apenas sessões comuns, com janelas completas.
    df=pd.concat([s,v,n,x],axis=1).sort_index().dropna()
    df=df[(df>0).all(axis=1)&np.isfinite(df).all(axis=1)]
    if len(df)<201 or df.index[-1]!=s.index[-1]: return None
    s,v,n,x=(df.iloc[:,i] for i in range(4))
    avg=lambda a,k:a.rolling(k).mean()
    regras=[
        ("S&P 500","SMA200",s,">",avg(s,200),15),
        ("S&P 500","SMA50",s,">",avg(s,50),10),
        ("Nasdaq-100","SMA200",n,">",avg(n,200),15),
        ("Nasdaq-100","SMA50",n,">",avg(n,50),10),
        ("VIX","limiar de 20",v,"<",v*0+20,15),
        ("VIX","SMA20",v,"<",avg(v,20),10),
        ("VXN","SMA20",x,"<",avg(x,20),10),
        ("VIX","fecho anterior",v,"<",v.shift(),5),
        ("VXN","fecho anterior",x,"<",x.shift(),5),
        ("S&P 500 · SMA50","SMA200",avg(s,50),">",avg(s,200),5)]
    total=0
    linhas=[]
    for nome,ref,a,op,b,p in regras:
        ok=a>b if op==">" else a<b
        total=total+ok*p
        linhas.append([nome,ref,float(a.iloc[-1]),op,float(b.iloc[-1]),p,bool(ok.iloc[-1])])
    return dict(linhas=linhas,hist=[[str(i),int(j)] for i,j in total.iloc[199:].tail(365).items()])

import sqlite3, threading
PRIORIDADE=set(WATCH80) | {"IMMR"} | set(os.getenv("WATCHLIST","").upper().replace(","," ").split())
_lock25=threading.Lock()
def banco25():
    LOCAL.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(LOCAL/"dados25.sqlite",timeout=20)
    db.execute("CREATE TABLE IF NOT EXISTS cache (id TEXT PRIMARY KEY, ts REAL, conteudo BLOB)")
    return db

def ler25(k,dias=3650):
    try:
        with _lock25:
            db=banco25()
            try: row=db.execute("SELECT ts,conteudo FROM cache WHERE id=?",(k,)).fetchone()
            finally: db.close()
        if row and k.startswith(("perfil:","votos:")) and time.gmtime(row[0])[:2]!=time.gmtime()[:2]:
            return None
        if row and time.time()-row[0]<dias*86400:
            return json.loads(gzip.decompress(row[1]))
    except Exception as exc: print("Leitura da cache:",k,type(exc).__name__)
    return None

def gravar25(k,v):
    try:
        blob=gzip.compress(json.dumps(v,default=str,allow_nan=False).encode(),compresslevel=2)
        with _lock25:
            db=banco25()
            try:
                db.execute("INSERT OR REPLACE INTO cache VALUES(?,?,?)",(k,time.time(),blob))
                db.commit()
            finally:db.close()
    except Exception as exc: print("Escrita da cache:",k,type(exc).__name__)

def etapa25(titulo,inicio):
    print(f"[Tempo] {titulo}: {time.perf_counter()-inicio:.1f} s",flush=True)
    return time.perf_counter()

def carregar_indices25():
    import yfinance as yf
    # Um único processo usa esta cache. Evita contenção com outras execuções.
    global _cache_yf
    _cache_yf = tempfile.TemporaryDirectory(prefix="sp500-yf-")
    yf.set_tz_cache_location(_cache_yf.name)
    from concurrent.futures import ThreadPoolExecutor
    def obter(t):
        for tentativa in range(1,4):
            try:
                z=yf.Ticker(t).history(period="5y",auto_adjust=False,timeout=30)["Close"]
                z=fechar_indice25(z)
                if len(z)<201:raise ValueError("histórico insuficiente")
                return z
            except Exception as exc:
                print(f"Mercado {t} {tentativa}/3: {exc}",flush=True)
                if tentativa<3:time.sleep(2**tentativa)
    nomes=["^VIX","^GSPC","^NDX","^VXN"]
    with ThreadPoolExecutor(max_workers=4) as pool:return list(pool.map(obter,nomes))

def fechar_indice25(z):
    from zoneinfo import ZoneInfo
    agora=dt.datetime.now(ZoneInfo("America/New_York"))
    limite=str(agora.date()-dt.timedelta(days=int(agora.time()<dt.time(16,30))))
    z=z.copy()
    z.index=z.index.strftime("%Y-%m-%d")
    z=z[(z.index<=limite)&np.isfinite(z)&(z>0)]
    return z[~z.index.duplicated(keep="last")].sort_index()

def estado25(sessao,series):
    if DEMO:return mercado(sessao,True) if sessao else None
    anterior=ler25("mercado")
    if not anterior:
        try:
            with (RAIZ/"dashboard.html").open(encoding="utf8") as f:
                resumo=json.JSONDecoder().raw_decode(f.read(512000).split("<script>const D=",1)[1])[0]
                if not resumo.get("demo"): anterior=resumo.get("mercado")
        except Exception:pass
    limite=sessao or dt.datetime.now(dt.timezone.utc).date().isoformat()
    atual=mercado(limite,False,series)
    if anterior and anterior.get("pontos") and anterior["data"]<=limite and (
            not atual or not atual.get("pontos") or atual["data"]<anterior["data"]):
        atual=dict(anterior,atraso=True,reserva=True,eventos=[])
        INCIDENTES.append("Mercado · último estado válido de "+atual["data"]+" · atualização falhou.")
    elif atual and atual.get("pontos"):
        if not sessao:atual["atraso"]=True
        if atual["atraso"]:INCIDENTES.append("Mercado · última sessão comum disponível: "+atual["data"])
        gravar25("mercado",atual)
    else:INCIDENTES.append("Mercado · sem pontuação completa disponível.")
    return atual

def dados_graf25(d):
    lo,hi=d.Low.rolling(9).min(),d.High.rolling(9).max()
    k=(100*(d.Close-lo).rolling(3).sum()/(hi-lo).rolling(3).sum()).replace([np.inf,-np.inf],np.nan)
    return [d.index.strftime("%Y-%m-%d").tolist(),d.Close.round(7).tolist(),
            [None if pd.isna(x) else round(float(x),4) for x in k],d.Volume.astype("int64").tolist()]

def historico_wsgi(environ,start_response):
    """Endpoint opcional para alojar com um servidor WSGI e HTTPS."""
    from urllib.parse import parse_qs
    import re
    origem=os.getenv("DASHBOARD_ORIGIN","https://luismig29.github.io")
    t=parse_qs(environ.get("QUERY_STRING","")).get("q",[""])[0]
    headers=[("Content-Type","application/json"),("Access-Control-Allow-Origin",origem)]
    if (environ.get("HTTP_ORIGIN")!=origem or environ.get("REQUEST_METHOD")!="GET"
        or environ.get("PATH_INFO")!="/historico" or not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,24}",t)):
        start_response("403 Forbidden",headers)
        return [b"{}"]
    try:
        corpo=json.dumps(maximo25(t),allow_nan=False,separators=(",",":")).encode()
    except Exception:
        start_response("503 Service Unavailable",headers)
        return [b"{}"]
    start_response("200 OK",headers+[("Cache-Control","public, max-age=3600")])
    return [corpo]

def maximo25(t):
    import yfinance as yf
    d=anterior15(t,True)
    if d is None or time.time()-caminho15(t).stat().st_mtime>3600:
        d=externo15(yf.Ticker(t),t,True)
    return dict(t=t,graf=dados_graf25(d))

def mercado(sessao, demo, series=None):
    try:
        if demo:
            idx=pd.bdate_range(end=sessao,periods=600).strftime("%Y-%m-%d")
            rng=np.random.default_rng(42)
            z=np.arange(len(idx))
            s=pd.Series(4900+2.8*z+135*np.sin(z/15)+rng.normal(0,26,len(z)),idx)
            nas=pd.Series(16200+9*z+540*np.sin(z/18)+rng.normal(0,135,len(z)),idx)
            v=pd.Series(19+4*np.sin(z/14)+rng.normal(0,1,len(z)),idx)
            v.iloc[-2:]=[21.,17.35]
            vxn=v+5+rng.normal(0,1,len(z))
            data=sessao
        else:
            if not series or any(z is None for z in series[:2]):return None
            n=4 if all(z is not None for z in series) else 2
            df=pd.concat(series[:n],axis=1,join="inner").loc[:sessao].dropna()
            if len(df)<201 and n==4:
                df=pd.concat(series[:2],axis=1,join="inner").loc[:sessao].dropna()
                n=2
            if len(df)<200:return None
            v,s=df.iloc[:,0],df.iloc[:,1]
            nas,vxn=(df.iloc[:,2],df.iloc[:,3]) if n==4 else (None,None)
            data=str(df.index[-1])
        if len(v)<21 or len(s)<200 or any(not np.isfinite(x).all() or x.min()<=0 for x in [v.tail(21),s.tail(200)]): return None
        a,b=map(float,v.iloc[-2:])
        m,n=map(float,v.rolling(20).mean().iloc[-2:])
        r=100*(b/a-1)
        eventos=[f"Ultrapassou {k} pontos" for k in (20,25,30,40) if a<=k<b]
        if a>=20>b: eventos.append("Regressou abaixo de 20")
        if r>15+1e-9: eventos.append("Subiu mais de 15%")
        if a>30 and r< -10-1e-9: eventos.append("Caiu mais de 10% após superar 30")
        if a<=m and b>n: eventos.append("Cruzou a SMA20 em alta")
        if a>=m and b<n: eventos.append("Cruzou a SMA20 em baixa")
        try:
            pontos=pontos_mercado(s,v,nas,vxn) if nas is not None else None
        except Exception as exc:
            print("Pontuação indisponível:",exc)
            pontos=None
        return dict(pontos=pontos,data=data,atraso=data!=sessao,v=b,ant=a,r=r,media=n,sp=float(s.iloc[-1]),
                    curta=float(s.tail(50).mean()),longa=float(s.tail(200).mean()),eventos=eventos)
    except Exception as exc:
        print("Mercado indisponível:",exc)
        return None

def ranking68(acoes,sessao,px=None):
    # O ranking original é preservado. O ano seguinte acompanha a mesma ação,
    # independentemente da sua posição ou pertença posterior ao índice.
    anos=ranking_base83(acoes,sessao)
    if DEMO:return anos
    arquivo=LOCAL/"seguintes83.json"
    try:
        cache=json.loads(arquivo.read_text(encoding="utf8"))
        if not isinstance(cache,dict):cache={}
    except (OSError,ValueError):cache={}
    mapa={a["t"]:a for a in acoes}
    for ano,r in sorted(anos.items()):
        if ano<"2025":continue
        posterior=anos.get(str(int(ano)+1))
        if not posterior:continue
        base,fim=r["fim"],posterior["fim"]
        if posterior["base"]!=base:continue
        chave=base+"_"+fim
        guardado=cache.get(chave,{})
        vals=dict(r.get("seg83",{})) if r.get("ate83")==fim else {}
        if isinstance(guardado,dict):
            vals.update({k:v for k,v in guardado.items() if isinstance(v,(float,int)) and np.isfinite(v) and v>=-100})
        outros={t:x for t,n,x in posterior["top"]}
        for t,n,x in r["top"]:
            u="BNY" if (ano,t)==("2025","BK") else t
            a=mapa.get(u,{})
            ytd=(a.get("ret15") or {}).get("ytd")
            valor=outros.get(u)
            if a.get("data")==fim and ytd and len(ytd)>4 and ytd[4]==base:
                valor=ytd[0]
            elif valor is None and t not in vals and px is not None:
                hist=px.get(u)
                if hist is not None and base in hist.index and fim in hist.index:
                    inicial,final=hist.at[pd.Timestamp(base),"Close"],hist.at[pd.Timestamp(fim),"Close"]
                    if inicial>0 and final>0:valor=100*(final/inicial-1)
            if valor is not None and np.isfinite(valor) and valor>=-100:vals[t]=round(float(valor),6)
        r.update(seg83=vals,ate83=fim)
        cache[chave]=vals
    try:
        manter={v["fim"]+"_"+v["ate83"] for y,v in anos.items() if y>="2025" and "ate83" in v}
        atomico(arquivo,json.dumps({k:v for k,v in cache.items() if k in manter},allow_nan=False).encode())
    except OSError:print("Não foi possível guardar os retornos do ano seguinte.")
    return anos

def ranking_base83(acoes,sessao):
    # Fechos ajustados e composição histórica Johnbrick123/sp500-data.
    # Nomes e símbolos históricos reconciliados com fja05680/sp500.
    import base64, math
    anos=json.loads(gzip.decompress(base64.b64decode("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")))
    if DEMO:return anos
    arquivo=LOCAL/"anuais68.json"
    try:
        anteriores=json.loads(arquivo.read_text(encoding="utf8")) if arquivo.exists() else {}
        for ano,reg in anteriores.items():
            if ano>="2026" and reg["fim"]>=anos.get(ano,{}).get("fim","") and len(reg["top"])==50:
                anos[ano]=reg
    except Exception as exc:print("Histórico anual indisponível",type(exc).__name__)
    if not sessao:return anos
    fim=str(sessao)[:10]
    ano=fim[:4]
    if ano<"2026" or fim<=anos.get(ano,{}).get("fim",""):return anos
    grupos={"GOOGL":"GOOG","NWSA":"NWS","FOXA":"FOX","UAA":"UA","DISCK":"DISCA"}
    universo=set()
    registos=[]
    for a in acoes:
        if "500" not in a.get("indices",[]):continue
        chave=grupos.get(a["t"],a["t"])
        universo.add(chave)
        ret=(a.get("ret15") or {}).get("ytd")
        if str(a.get("data"))[:10]!=fim or not ret or not isinstance(ret[0],(int,float)) or not math.isfinite(ret[0]):continue
        if ret[4][:7]!=str(int(ano)-1)+"-12":continue
        registos.append((ret[4],chave,a["t"],a["nome"],ret[0]))
    if len(registos)<400:return anos
    from collections import Counter
    base=Counter(r[0] for r in registos).most_common(1)[0][0]
    validos={}
    for data,chave,t,nome,x in sorted(registos,key=lambda r:(-r[4],r[2])):
        if data==base:validos.setdefault(chave,[t,nome,x])
    if len(validos)<400:return anos
    anos[ano]=dict(base=base,fim=fim,total=len(universo),n=len(validos),top=list(validos.values())[:50],fonte="Yahoo Finance · composição do dashboard")
    try:atomico(arquivo,json.dumps({k:v for k,v in anos.items() if k>="2026"},ensure_ascii=False).encode())
    except OSError as exc:print("Cache anual indisponível",type(exc).__name__)
    return anos

def main():
    INCIDENTES.clear()
    inicio25=passo25=time.perf_counter()
    try:series25=None if DEMO else carregar_indices25()
    except Exception as exc:
        print("Erro na recolha do mercado:",type(exc).__name__)
        series25=None
    if not DEMO and os.getenv("GITHUB_ACTIONS")=="true" and not ler25("mercado"):
        try:
            owner,project=os.environ["GITHUB_REPOSITORY"].split("/")
            url=f"https://{owner.lower()}.github.io/{project}/"
            with urllib.request.urlopen(url,timeout=10) as resp:
                topo=resp.read(512000).decode("utf-8",errors="ignore")
            prev=json.JSONDecoder().raw_decode(topo.split("<script>const D=",1)[1])[0]
            if not prev.get("demo") and (prev.get("mercado") or {}).get("pontos"):
                gravar25("mercado",prev["mercado"])
        except Exception as exc:print("Sem estado publicado anterior:",type(exc).__name__)
    passo25=etapa25("Índices de mercado",passo25)
    partes = []
    origens = {}
    pertenças = {}
    for ind in INDICES_ATIVOS:
        tag=int(ind[2:]) if ind.startswith("sp") else ind
        arquivo=LOCAL/"indices"/(ind+".csv")
        try:
            tabela=componentes(tag) if isinstance(tag,int) else componentes_nasdaq100() if ind=="nasdaq100" else componentes_ftse100() if ind=="ftse100" else componentes_msci()
            if tabela is None or tabela.empty:raise ValueError("Índice vazio")
            if not DEMO:
                try:atomico(arquivo,tabela.to_csv(index=False).encode())
                except OSError:INCIDENTES.append(ind+" · cache da composição indisponível")
        except Exception as exc:
            if ind in ("nasdaq100","ftse100") and not arquivo.exists() and len(INDICES_ATIVOS)>1:
                aviso=("Nasdaq-100" if ind=="nasdaq100" else "FTSE 100")+" indisponível · cobertura parcial. Continuam os restantes índices."
                INCIDENTES.append(aviso)
                print(aviso,flush=True)
                continue
            if not arquivo.exists():raise RuntimeError("Sem composição para "+ind+". Painel anterior preservado.") from exc
            tabela=pd.read_csv(arquivo,dtype=str,keep_default_na=False)
            INCIDENTES.append(ind+" · composição recuperada da cache de "+dt.datetime.fromtimestamp(arquivo.stat().st_mtime).date().isoformat())
        if tabela is not None and not tabela.empty:
            for ticker in tabela.Symbol:
                origens.setdefault(ticker, tag)
                pertenças.setdefault(ticker,set()).add(str(tag))
            partes.append(tabela)
    emp = pd.concat(partes, ignore_index=True).drop_duplicates("Symbol") if partes else empresas().drop_duplicates("Symbol")
    indice = set(emp.Symbol)
    extra = [(t, *v) for t,v in {**ADICIONAIS,**LISTA}.items() if t not in indice]
    emp = pd.concat([emp, pd.DataFrame(extra,columns=emp.columns)],ignore_index=True)
    ticks = list(emp.Symbol); px = cotacoes(ticks+list(ETF.values())+["SPY","EURUSD=X","GBPUSD=X","CHFUSD=X","DKKUSD=X"])
    todos=ticks+list(ETF.values())+["SPY","EURUSD=X","GBPUSD=X","CHFUSD=X","DKKUSD=X"]
    px=recuperar_precos(px,todos)
    passo25=etapa25("Listas e cotações",passo25)
    refs=referencias75(px,ticks,series25)
    print("Referências por bolsa:",{k:str(d.date()) for k,d in refs.items()},flush=True)
    print("Históricos recuperados da cache:",len(CACHE),flush=True)
    spy=px.get("SPY")
    if validar_sessao("SPY",spy,refs):spy=None
    if spy is None:INCIDENTES.append("SPY indisponível ou desatualizado · comparação suspensa")
    def _fx(par, demo_val):
        if DEMO: return demo_val
        df_fx = px.get(par)
        if par in CACHE or df_fx is None or df_fx.empty or (dt.datetime.now(dt.timezone.utc).date()-df_fx.index[-1].date()).days>4:return None
        taxa=positivo(df_fx.Close.iloc[-1])
        return taxa if taxa and .01<taxa<10 else None
    fx_usd = {
        "USD": 1.0,
        "EUR": _fx("EURUSD=X", 1.10),
        "GBP": _fx("GBPUSD=X", 1.27),
        "GBp": (_fx("GBPUSD=X", 1.27) / 100.0) if _fx("GBPUSD=X", 1.27) else None,
        "CHF": _fx("CHFUSD=X", 1.13),
        "DKK": _fx("DKKUSD=X", 0.147),
    }
    avisos = INCIDENTES
    def avisar(rotulo, itens):
        if itens:
            mensagem = f"{rotulo} ({len(itens)}): " + ", ".join(itens)
            avisos.append(mensagem)
            print(mensagem, flush=True)
    avisar("Ações sem cotações válidas após 3 tentativas", [t for t in ticks if t not in px])
    avisar("Histórico inferior a 210 sessões", [f"{t} ({len(px[t])})" for t in ticks
                                              if t in px and len(px[t]) < MIN_SESSOES])
    avisar("Referências sem histórico suficiente", [t for t in [*ETF.values(), "SPY"]
                                                   if t not in px or len(px[t]) < MIN_SESSOES])
    ref15=serie15(spy,"SPY")
    setores15={k:serie15(px.get(t),t) if not validar_sessao(t,px.get(t),refs) else None for k,t in ETF.items()}
    acoes, pendentes = [], []
    for _, x in emp.iterrows():
        d = px.get(x.Symbol)
        t_sym = x.Symbol
        moeda_ini = (
            "EUR" if t_sym.endswith((".AS", ".PA", ".DE", ".MI", ".MC")) else
            "GBp" if t_sym.endswith(".L") else
            "CHF" if t_sym.endswith(".SW") else
            "DKK" if t_sym.endswith(".CO") else
            "USD"
        )
        a = dict(t=t_sym, nome=x.Security, setor=x["GICS Sector"], lista=t_sym in LISTA,
                 indice=t_sym in indice, adicional=t_sym in ADICIONAIS, moeda=moeda_ini)
        a.update(etf15=ETF.get(a["setor"]),ret15=retornos15(serie15(d,t_sym),ref15,setores15.get(a["setor"])))
        longo=d; d=tecnico15(d)
        a.update(indices=sorted(pertenças.get(x.Symbol,())),origemIndice=origens.get(x.Symbol),**medidas(d),**volume_sessao(d,t_sym))
        a.update(adicionais14(d,spy))
        a["cache75"]=t_sym in CACHE
        motivo=validar_sessao(t_sym,d,refs)
        sinal=None
        if not motivo:
            try:
                sinal=analisar(d)
                if not sinal.get("serie"):motivo="Indicadores indefinidos"
            except (ArithmeticError,ValueError,IndexError,TypeError) as exc:
                motivo="Falha no cálculo · "+type(exc).__name__
        if motivo and motivo.startswith("Histórico curto") and len(d)>=2:
            parcial76(a,d)
            a["pico69"]=topo69(longo,t_sym)
            a["graf"].append(passado20(longo,t_sym,a["graf"]))
            pendentes.append(a)
            continue
        if motivo:
            pendentes.append(dict(a,decisao="Sem dados",problema=motivo,formacao=motivo,linhas=[],ind=[],
                    preco=None if d is None else round(float(d.Close.iloc[-1]),4),
                    data=None if d is None else str(d.index[-1].date())))
            continue
        a.update(sinal)
        a["pico69"]=topo69(longo,t_sym)
        a["graf"].append(passado20(longo,t_sym,a["graf"]))
        a["ytd"]=a["ret15"].get("ytd",[None])[0]
        a["potencial"] = round(100*(a["alvo"]/a["preco"]-1),2) if a["alvo"] and a["preco"]>0 else None
        acoes.append(a)
    if not any(a["indice"] for a in acoes): sys.exit("Sem sinais válidos. Painel anterior preservado. Verifique a ligação e a data da última atualização.")
    from collections import Counter
    motivos=Counter(a["problema"] for a in pendentes)
    print("Sinais válidos:",len(acoes),"/",len(ticks),"· Exclusões:",dict(motivos),flush=True)
    ncache=sum(a["cache75"] for a in acoes)
    if ncache:avisos.append(f"{ncache} ações com fecho recuperado da cache e validado para a sessão da bolsa. Consulta a data em cada linha.")
    etfs_cache=[t for t in ["SPY",*ETF.values()] if t in CACHE and not validar_sessao(t,px.get(t),refs)]
    if etfs_cache:avisos.append("Referências em cache · "+", ".join(f"{t} ({px[t].index[-1].date()})" for t in etfs_cache))
    cobertura75(len(acoes),len(ticks),spy)
    ultima = max(a["data"] for a in acoes)
    avisar("Sessão anterior à mais recente", [f"{a['t']} ({a['data']})" for a in acoes if a["data"] < ultima])
    passo25=etapa25("Cálculo técnico",passo25)
    if enriquecer(acoes+pendentes):
        avisos.append("O fornecedor limitou as consultas financeiras. Alguns perfis ficaram incompletos.")
    print("Perfis com votos disponíveis:",sum(bool(a.get("votos")) for a in acoes+pendentes),"de",len(acoes+pendentes),flush=True)
    for a in acoes+pendentes:
        valor=a.pop("capLocal",None)
        moeda=a.pop("capMoeda",None)
        if moeda and moeda!=a["moeda"] and not {moeda,a["moeda"]}<={"GBp","GBX","GBP"}:
            a["alertaFX"]="Divisa diferente da prevista para a bolsa · conversão suspensa"
            valor=None
            a["alvoA"]=None
            a["fonteCap"]="Verificar divisa"
        if moeda and moeda not in ("USD","EUR","CHF","GBP","GBp","GBX","DKK"):
            a["alertaFX"]="Divisa sem conversão em USD"
            valor=None
        if moeda and moeda.isalpha() and len(moeda)<=5:a["moeda"]=moeda
        if moeda in ("GBp","GBX") and a.get("alvoA"):
            a["alvoA"]=None
            a["alertaFX"]="Alvo dos analistas omitido · escala GBP/GBp por confirmar"
        if "Escala" in a.get("fonteCap",""):a["alertaFX"]=a["fonteCap"]
        taxa=positivo(fx_usd.get("GBp" if moeda=="GBX" else moeda))
        if valor and not taxa: a["alertaFX"]=a["fonteCap"]="Câmbio indisponível para "+str(moeda)
        a["capUSD"]=round(valor*taxa) if valor and taxa and taxa>0 else None
        a["capGrupo"]=dimensao(a["capUSD"])
        a["ajustado"]=round(a["potencial"]/a["atrPct"],2) if a.get("potencial") is not None and a.get("atrPct") else None
        alvo_a, preco_atual = a.get("alvoA"), a.get("preco")
        if isinstance(alvo_a,(int,float)) and isinstance(preco_atual,(int,float)) and preco_atual>0:
            upside=(alvo_a/preco_atual-1)*100
            a["upsideAnalistas"]=round(upside,2)
            a["avaliacao"]="Subvalorizada" if upside>=15 else "Sobrevalorizada" if upside<=-15 else "Valor justo"
        else:
            a["upsideAnalistas"]=None
            a["avaliacao"]="Sem dados"
    alvos_mensais(acoes+pendentes,dt.datetime.now(dt.timezone.utc).date())
    print("Capitalização em USD:",sum(bool(a["capUSD"]) for a in acoes+pendentes),"de",len(acoes+pendentes))
    avisar("Sem consenso disponível entre as ações consultadas",
           [a["t"] for a in acoes if a["pontos"] >= 3 and a.get("media") is None])
    _,sp,_ = comparar_ytd(spy,spy)
    setores = []
    # A decisão não depende de existir um ETF de referência para o setor.
    for a in acoes:
        a["decisao"]=a["tecnica"]
        if a["tecnica"]=="Compra forte" and not ((a.get("media") or 9)<=2.0 and (a.get("n") or 0)>=10):
            a["decisao"]="Compra"
    for nome, etf in ETF.items():
        grupo = [a for a in acoes if a["setor"]==nome]
        y,referencia,corte=comparar_ytd(None if validar_sessao(etf,px.get(etf),refs) else px.get(etf),spy)
        for a in grupo:
            a["supera"] = a["ytd"] > y if y is not None and a["ytd"] is not None else None
        setores.append(dict(nome=nome, ytd=y, etf=etf, referencia=referencia, corte=corte, rel=None if y is None else round(y-referencia,2),
            batem=sum(a["supera"] is True for a in grupo) if y is not None else None, fortes=sum(a["decisao"]=="Compra forte" for a in grupo), compras=sum(a["decisao"]=="Compra" for a in grupo)))
    setores.sort(key=lambda s: -(s["ytd"] if s["ytd"] is not None else -999))
    mes = dt.datetime.now(dt.timezone.utc).month
    nomes_meses = "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()
    dados = dict(recolha=int(time.time()),ampliado=AMPLIAR,meses=[nomes_meses[mes-2],nomes_meses[mes-1]],demo=DEMO, data=ultima, total=len(ticks), analisadas=len(acoes),
                 gerado=dt.datetime.now(dt.timezone.utc).strftime("%d/%m/%Y %H:%M UTC"), sp=sp, setores=setores, acoes=acoes+pendentes)
    passo25=etapa25("Perfis, resultados e notícias",passo25)
    out = RAIZ/("dashboard_demo.html" if DEMO else "dashboard.html")
    sessao,dataAnterior,rankingAnterior=comparar_sessoes(out,px,acoes)
    if spy is None:sessao,dataAnterior,rankingAnterior=None,None,[]
    dados.update(versao=26,parciais81=sum(bool(a.get("parcial76")) for a in pendentes),watch80=WATCH80,ncache75=ncache,spyPico69=topo69(spy,"SPY"),mercado=estado25(sessao,series25),servico25=os.getenv("HISTORICO_URL","").rstrip("/"),avisos=avisos,cache=sorted(CACHE))
    def serializar(obj):
        return json.dumps(obj, default=float, separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    calendarios, blocos = {}, []
    separado="--separado" in sys.argv
    if separado:(RAIZ/"historicos").mkdir(exist_ok=True)
    for a in sorted(dados["acoes"],key=lambda x:(not x["lista"],-x.get("pontos",-99))):
        if "graf" not in a: continue
        datas,*valores=a["graf"]
        if separado:
            base="historicos/"+hashlib.sha256(a["t"].encode()).hexdigest()[:24]
            a["ficheiro25"]=base+".json?v="+str(dados["recolha"])
            a["longo25"]=base+"-l.json?v="+str(dados["recolha"])
            a["max25"]=DEMO or a["t"] in PRIORIDADE
            (RAIZ/(base+".json")).write_text(serializar([datas,*valores[:3]]),encoding="utf8")
            (RAIZ/(base+"-l.json")).write_text(serializar(valores[3]),encoding="utf8")
            a.pop("graf")
            continue
        if not DEMO and a["t"] not in PRIORIDADE:a.update(limitado25=True,arquivo25=True)
        cal=calendarios.setdefault(tuple(datas),len(calendarios))
        a["graf"]=len(blocos)+1
        blocos.append(f'<script type="application/json" id="graf-{a["graf"]}">'+serializar([cal,*valores])+'</script>')
    if ref15 is not None:
        pares66=[[str(data.date()),round(float(preco),6)] for data,preco in ref15.items() if np.isfinite(preco) and preco>0]
        if separado:
            (RAIZ/"historicos/spy66.json").write_text(serializar(pares66),encoding="utf8")
            dados["spy66"]="historicos/spy66.json?v="+str(dados["recolha"])
        else:
            blocos.append('<script type="application/json" id="spy66">'+serializar(pares66)+'</script>')
    dados["calendarios"]=list(calendarios)
    resumo={k:v for k,v in dados.items() if k not in ("calendarios","acoes")}
    pagina=HTML.replace("__RESUMO__",serializar(resumo)).replace("__DADOS__",serializar(dict(acoes=dados["acoes"],anuais68=ranking68(dados["acoes"],sessao,px),calendarios=dados["calendarios"],sessao=sessao,dataAnterior=dataAnterior,rankingAnterior=rankingAnterior)))
    salvar_painel(out,pagina+"".join(blocos),dados["acoes"],sessao or ultima)
    etapa25("Ranking e publicação local",passo25)
    etapa25("TOTAL",inicio25)
    print("Criado:", out, "|", len(acoes), "ações"); 
    if not separado and not DEMO and not os.getenv("CI"): webbrowser.open(out.resolve().as_uri())

if __name__ == "__main__":
    if "--pesquisa" in sys.argv:
        if DEMO: sys.exit("Usa --pesquisa sem --demo.")
        pesquisa_local()
    else:
        main()
