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

ADICIONAIS = {"IMMR": ("Immersion Corporation", "Information Technology")}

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
INDICES_DISPONIVEIS = ("sp500", "sp400", "sp600", "ftse100", "msci")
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
    return (["sp500", "sp400"] if AMPLIAR else ["sp500"]) + ["sp600", "ftse100", "msci"]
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

def componentes_ftse100():
    colunas=["Symbol","Security","GICS Sector"]
    if DEMO:
        return pd.DataFrame([(f"FT{i:03d}.L",f"FTSE fictícia {i}",list(ETF)[i%11]) for i in range(40)],columns=colunas)
    try:
        req=urllib.request.Request("https://en.wikipedia.org/wiki/FTSE_100_Index",headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=30) as resp:
            tabelas=pd.read_html(io.StringIO(resp.read().decode()))
        for tabela in tabelas:
            nomes={c:str(c).split("[")[0].strip() for c in tabela.columns}
            t=tabela.rename(columns=nomes).copy()
            ticker=next((c for c in t if c.lower() in ("ticker","epic","ticker symbol","tidm")),None)
            if ticker and "Company" in t:
                t=t.rename(columns={ticker:"Ticker"})
                break
        else: raise ValueError("Tabela de componentes do FTSE 100 indisponível")
        t["Symbol"]=t["Ticker"].astype(str).str.strip().str.replace(".","",regex=False)+".L"
        t["Security"]=t["Company"].astype(str).str.strip()
        setor_col = "FTSE Industry Classification Benchmark sector[14]" if "FTSE Industry Classification Benchmark sector[14]" in t.columns else next((c for c in t.columns if "sector" in c.lower()), None)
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

def cotacoes(ticks):
    if DEMO:
        r = np.random.default_rng(1); idx = pd.bdate_range(end="2026-12-28", periods=320); out = {}
        for t in ticks:
            c = 100*np.exp(np.cumsum(r.normal(r.normal(.0005,.001), .015, len(idx))))
            out[t] = pd.DataFrame({"Close":c,"High":c*1.01,"Low":c*.99,"Volume":r.integers(1e6,5e6,len(idx))}, index=idx)
        return out
    import yfinance as yf
    # Um único processo usa esta cache. Evita contenção com outras execuções.
    global _cache_yf
    _cache_yf = tempfile.TemporaryDirectory(prefix="sp500-yf-")
    yf.set_tz_cache_location(_cache_yf.name)
    ticks = list(dict.fromkeys(ticks))
    out = {}
    campos = ["Close", "High", "Low", "Volume"]

    def obter(lote):
        try:
            dados = yf.download(lote, period="2y", auto_adjust=True, group_by="ticker",
                                threads=False, progress=False, timeout=15)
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
                out[t] = df

    for i in range(0, len(ticks), 50):
        obter(ticks[i:i+50])
    # O yfinance pode devolver colunas vazias sem lançar uma exceção.
    for tentativa in (2, 3):
        faltam = [t for t in ticks if t not in out]
        if not faltam:
            break
        print(f"Tentativa {tentativa}/3: {', '.join(faltam)}", flush=True)
        time.sleep(2 ** (tentativa - 1))
        for t in faltam:
            obter([t])
    return out

def pivots(s, k=5, maior=True):
    f = max if maior else min
    return [i for i in range(k, len(s)-k) if s[i] == f(s[i-k:i+k+1])]

def formacao(c, h, l):
    """Heurística sobre os últimos 120 dias. Devolve (nome, sinal, alvo)."""
    c, h, l = c[-120:], h[-120:], l[-120:]; p = c[-1]
    T, F = pivots(h), pivots(l, maior=False)
    if len(T) >= 3:
        a,b,d = T[-3:]; neck = l[a:d+1].min()
        if h[b] > max(h[a],h[d])*1.02 and abs(h[a]/h[d]-1) < .04 and p < neck: return "Ombro-cabeça-ombro", -1, neck-(h[b]-neck)
    if len(F) >= 3:
        a,b,d = F[-3:]; neck = h[a:d+1].max()
        if l[b] < min(l[a],l[d])*.98 and abs(l[a]/l[d]-1) < .04 and p > neck: return "OCO invertido", 1, neck+(neck-l[b])
    if len(F) >= 2 and F[-1]-F[-2] >= 10 and abs(l[F[-1]]/l[F[-2]]-1) < .03:
        neck = h[F[-2]:F[-1]+1].max()
        if neck < p < neck*1.08: return "Fundo duplo confirmado", 1, neck+(neck-l[F[-1]])
    if len(T) >= 2 and T[-1]-T[-2] >= 10 and abs(h[T[-1]]/h[T[-2]]-1) < .03:
        neck = l[T[-2]:T[-1]+1].min()
        if neck*.92 < p < neck: return "Topo duplo confirmado", -1, neck-(h[T[-1]]-neck)
    topo, fundo = h[-41:-1].max(), l[-41:-1].min()
    if (topo-fundo)/p < .15:
        if p > topo: return "Rutura de retângulo (alta)", 1, topo+(topo-fundo)
        if p < fundo: return "Rutura de retângulo (baixa)", -1, fundo-(topo-fundo)
    if len(T) >= 2 and len(F) >= 2:
        st, sf = h[T[-1]]/h[T[-2]]-1, l[F[-1]]/l[F[-2]]-1
        if abs(st) < .015 and sf > .02: return "Triângulo ascendente", 1, h[T[-1]]+(h[T[-1]]-l[F[-2]])
        if abs(sf) < .015 and st < -.02: return "Triângulo descendente", -1, l[F[-1]]-(h[T[-2]]-l[F[-1]])
        if st < -.01 and sf > .01: return "Triângulo simétrico", 0, None
    return "Sem formação clara", 0, None

def linhas_formacao(h,l,nome):
    h,l=h[-120:],l[-120:]
    T,F=pivots(h),pivots(l,maior=False)
    fim=len(h)-1
    def linha(idx,arr):
        return [[int(i-fim),round(float(arr[i]),3)] for i in idx]
    def horizontal(inicio,x):
        return [[inicio-fim,round(float(x),3)],[0,round(float(x),3)]]
    if nome.startswith("Triângulo"):
        return [linha(T[-2:],h),linha(F[-2:],l)]
    if "retângulo" in nome:
        return [horizontal(fim-40,max(h[-41:-1])),horizontal(fim-40,min(l[-41:-1]))]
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
    nome, s, alvo = formacao(c.values, h.values, l.values)
    pontos = sum(x[2] for x in ind) + {"Alta":2,"Lateral":0,"Baixa":-2}[tend] + 2*s
    dec = "Compra forte" if pontos>=7 else "Compra" if pontos>=3 else "Manter" if pontos>=-2 else "Venda"
    if alvo is None:
        alvo = h.iloc[-252:].max(); origem = "máximo de 52 semanas"
        if alvo <= p*1.02: alvo, origem = None, "sem alvo (em máximos)"
    else: origem = "altura da formação"
    if alvo is not None and (alvo <= 0 or (s < 0 and alvo >= p) or (s > 0 and alvo <= p)):
        alvo, origem = None, "projeção inválida ou já atingida"
    stop = l.iloc[-20:].min()*.99
    rr = (alvo-p)/(p-stop) if alvo and alvo>p>stop else None
    ano = c[c.index.year < c.index[-1].year]
    f = lambda x: None if x is None or pd.isna(x) else round(float(x),2)
    # Reutilizar o calendário de cada bolsa e calcular as médias só ao abrir o gráfico.
    graf = [c.index.strftime("%Y-%m-%d").tolist(), c.round(7).tolist(),
            [None if pd.isna(x) else round(float(x),4) for x in K],
            v.astype("int64").tolist()]
    return dict(prazo=horizonte(ind,tend,s) if pontos>=3 else None, graf=graf, linhas=linhas_formacao(h.values,l.values,nome), preco=f(p), tendencia=tend, formacao=nome, alvo=f(alvo), origem=origem, stop=f(stop), rr=f(rr), rrReal=float(rr) if rr is not None else None,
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

def recolher_noticias(ordem, parar):
    import yfinance as yf
    erros=0
    for a in ordem:
        if parar.is_set(): break
        try:
            itens=yf.Ticker(a["t"]).get_news(count=8,tab="news")
            a["noticias"]=selecionar_noticias(itens,dt.datetime.now(dt.timezone.utc))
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
        canais=[pool.submit(recolher_noticias,ordem[i::2],parar_noticias) for i in range(2)]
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
    moeda=str(i.get("currency") or moeda).strip()
    valor=positivo(i.get("marketCap"))
    if valor: return valor,moeda,"Perfil"
    n=positivo(i.get("sharesOutstanding"))
    preco=positivo(i.get("currentPrice")) or positivo(i.get("regularMarketPrice"))
    if n and preco: return positivo(n*preco),moeda,"Estimativa por ações em circulação e cotação"
    if empresa is not None:
        try:
            dados=empresa.fast_info
            valor=positivo(dados["market_cap"])
            if valor:
                try: moeda=dados["currency"] or moeda
                except Exception: pass
                return valor,moeda,"Cotação rápida"
        except Exception: pass
    return None,moeda,"Sem capitalização disponível"

def perfis(acoes, limitar):
    import math
    if not DEMO:
        import yfinance as yf
    limites = falhas_votos = 0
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
        elif limites<3 and not limitar.is_set():
            empresa = None
            try:
                empresa = yf.Ticker(t)
                i = empresa.info or {}
                limites = 0
            except Exception as exc:
                print("Perfil indisponível:",t,type(exc).__name__,flush=True)
                if "RateLimit" in type(exc).__name__ or "429" in str(exc):
                    limites += 1
                    if limites>=3: limitar.set()
                    if limites<3: time.sleep(10*limites)
        if not DEMO and falhas_votos<3:
            if empresa is None: empresa=yf.Ticker(t)
            try:
                recs=empresa.get_recommendations()
                a["votos"]=contar_opinioes(recs)
                a["anterior"]=contar_opinioes(recs,"-1m")
                falhas_votos=0
            except Exception as exc:
                falhas_votos+=1
                print("Distribuição indisponível:",t,type(exc).__name__,flush=True)
        capital,a["capMoeda"],a["fonteCap"]=obter_capital(i,empresa if i and not a.get("capNasdaq") and not limites and not limitar.is_set() else None,a["moeda"])
        if DEMO:
            k=sum(map(ord,t))
            a["fonteCap"]="Demonstração"
            capital=[350e9,55e9,5e9,900e6,None][k%5]
        alternativo=a.pop("capNasdaq",None)
        if alternativo and a["capMoeda"]=="USD" and (not capital or a["fonteCap"].startswith("Estimativa")):
            capital=alternativo
            a["fonteCap"]="Nasdaq · Stock Screener"
        a["capLocal"]=capital if isinstance(capital,(int,float)) and math.isfinite(capital) and capital>0 else None
        a["fin"] = resumo_financeiro(i,a["setor"])
        for chave, campo in (("media","recommendationMean"),("n","numberOfAnalystOpinions"),("alvoA","targetMeanPrice")):
            x = i.get(campo)
            if isinstance(x,(float,int)) and math.isfinite(x) and x>0: a[chave]=x
    return limites>=3 or falhas_votos>=3

HTML = """<!doctype html><html lang=pt><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>S&amp;P and All world indexes stocks analysis</title>
<style>body{font:14px system-ui;margin:0;padding:16px;background:#f4f7f8;color:#112c43}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}
.c{background:#fff;border-radius:8px;padding:12px;cursor:pointer;border:2px solid transparent}.c:hover{border-color:#00746c}table{width:100%;border-collapse:collapse;background:#fff}
td,th{padding:6px;border-bottom:1px solid #dde5e8;text-align:left}tbody tr{cursor:pointer}.w{overflow-x:auto}.p{color:#00746c}.n{color:#b44130}input{padding:8px;margin:10px 0}button,.c{cursor:pointer;font:inherit}button{background:#124257;color:white;border:0;padding:10px;border-radius:6px;margin:4px}
table{font-size:11.5px;table-layout:auto}th{background:#13354a;color:white;font-size:10.5px;line-height:1.15;white-space:normal}tr.grupos th{background:#0b2333;font-size:9.5px;text-transform:uppercase;letter-spacing:.4px;color:#9fefda;border-bottom:1px solid #2b5570;text-align:center;padding:3px 2px}td,th{padding:4px 3px;vertical-align:middle}small{font-size:10px;line-height:1.15}tr.venda,tr.venda *{background:#fff0ef;color:#af1823}
tbody tr:hover{outline:2px solid #317e80;outline-offset:-2px}.fav{color:#995700}small{display:block;font-size:12px}td:nth-child(2){min-width:145px}
summary{cursor:pointer;color:#075663}#det{scroll-margin:14px}#q{width:210px}h1{margin:0}#tab{max-height:none;overflow:visible}thead{position:sticky;top:0;z-index:2}

#watch{background:#113c58;color:white;text-align:left;margin:0}#watch:hover{background:#125e68}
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
#tab th:nth-child(n+4):nth-child(-n+8){background:#075c60}
#tab tr:not(.venda) td:nth-child(n+4):nth-child(-n+8){background:#eef9f7}
#tab td:nth-child(5){font-size:20px;font-weight:750;text-align:center}
#tab td:nth-child(3),#tab th:nth-child(3){position:sticky;left:0;min-width:146px;max-width:185px}
#tab td:nth-child(3){background:white;border-left:5px solid var(--cor);z-index:1;box-shadow:1px 0 #d8e3e8}
#tab .venda td:nth-child(3){background:#fff0ef}
#tab td:nth-child(3) b{font-size:17px}
#tab .empresa{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:180px}
#tab td:nth-child(4){min-width:102px}
#tab td:nth-child(7){min-width:112px}
#tab td:nth-child(8){min-width:104px}
#tab td:nth-child(11){white-space:nowrap}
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
 #tab td:nth-child(3),#tab td:nth-child(7),#tab td:nth-child(14){text-align:left}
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
#tab td:nth-child(18) .mudanca{font-size:clamp(10px,.77vw,14px);white-space:normal;background:transparent}

.topo,.buscaTopo{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.topo{justify-content:space-between}
.topo h1{font-size:clamp(19px,1.85vw,30px);line-height:1.2}
.buscaTopo{position:relative;max-width:100%}
.buscaTopo button,.buscaTopo #q{margin:0;box-sizing:border-box;border-radius:7px;padding:8px 11px;font:inherit}
.buscaTopo #q{width:clamp(200px,18vw,315px);border:1px solid #b4c5d1;flex:1;min-width:155px}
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
#watch{padding:12px;line-height:1.42;border:2px solid #113c58;border-radius:8px}
#watch .p{color:#83efd0}#watch .n{color:#ffb5ac}#watch small{color:#daebf5;margin-top:3px}
#watch[aria-pressed=true]{border-color:#10a18c}
</style>
<header class="topo"><h1>S&amp;P and All world indexes stocks analysis</h1><div class="buscaTopo"><input id=q type=search maxlength=100 placeholder="Nome da empresa ou ticker" aria-label="Pesquisar todas as ações"><button id=buscarYahoo title="Pesquisar no Yahoo Finance">Yahoo Finance</button><button id=sino type=button aria-haspopup=dialog aria-label="Notificações da Watch List"><svg aria-hidden=true width=21 height=21 viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M18 9a6 6 0 0 0-12 0c0 6-3 6-3 8h18c0-2-3-2-3-8M10 21h4M12 2v1"/></svg><span hidden id=novoAlerta></span></button><button id=ajudaTopo aria-haspopup="dialog">Ajuda</button>
<div id=painelYahoo><button id=fecharBusca aria-label="Fechar resultados">×</button><div id=resultadosYahoo role=status></div></div></div></header><dialog id=avisosWatch aria-labelledby=tituloAvisos><form method=dialog><button style="float:right">Fechar ×</button></form><h2 id=tituloAvisos>Watch List · Mudanças de decisão</h2><p>Abre um aviso para ler a justificação. Ao fechar o painel, só ficam os avisos por ler.</p><div id=listaAvisos></div></dialog>
<dialog id=guiaTopo aria-labelledby=tituloAjuda><form method=dialog><button style="float:right">Fechar ×</button></form><h2 id=tituloAjuda>Pesquisa e análise</h2>
<small>A pesquisa por nome ou ticker ignora os filtros. Apaga o texto para voltar à seleção anterior.</small>
<details><summary>Como ativar a pesquisa externa</summary><p>Na página publicada, executa no computador <code>python dashboard_sp500.py --pesquisa</code> e mantém o terminal aberto. O serviço local requer pandas, numpy e yfinance. Se necessário, autoriza a ligação local no navegador.</p>
<p>Escreve o nome ou símbolo, escolhe «Pesquisar no Yahoo Finance» e seleciona a ação. Só a consulta externa envia o texto pesquisado ao fornecedor. Marca a caixa na tabela para guardar uma cópia no navegador. Repete a consulta para atualizar as cotações externas. Estas ações ficam fora do ranking diário dos índices.</p></details>

<details><summary>Como interpretar a ordem e o potencial de lucro</summary>
<p>A ordenação começa pela decisão (Compra forte, Compra, Manter e Venda), seguida pela qualidade ajustada ao risco: maior Ganho/Risco (G/R), maior Potencial em ATR, confluência de prazo (Ambos, Curto prazo e Médio prazo), apoio dos analistas (%) e, por fim, ordem alfabética do símbolo. Os valores indisponíveis ficam no fim do grupo em que o critério é aplicado. A posição compara todas as ações analisadas no mesmo setor.</p>
<p>A percentagem soma os votos de Compra e Compra forte e divide pelo total das cinco categorias. A ordenação usa a fração antes do arredondamento. A opinião mais votada continua visível junto às barras.</p>
<p>Sete indicadores, tendência (±2) e formação gráfica (±2). Compra a partir de 3 pontos. Compra forte a partir de 7 com média dos analistas até 2 e pelo menos 10 opiniões. Manter entre −2 e 2. Venda abaixo de −2.</p>
<p><b>Curto prazo (1 a 4 semanas)</b> exige pelo menos três sinais positivos entre EMA 20, PPO 10−30 (%), MACD e momento de 10 sessões, ou dois com OBV a subir. <b>Médio prazo (mais de 1 até 6 meses)</b> requer preço acima da SMA 50 e SMA 50 acima da SMA 200, ou uma formação de alta. <b>Ambos</b> significa que as duas regras se verificam. Estes horizontes são indicativos e não correspondem a prazos garantidos para atingir o alvo.</p>
<p>Capitalização em USD, em milhares de milhões. Small Cap abaixo de 2, Mid Cap de 2 a menos de 10, Large Cap de 10 a menos de 200 e Mega Cap a partir de 200. Quando o perfil não inclui a capitalização, o painel pode usar o Nasdaq Stock Screener para títulos em USD, uma estimativa pela cotação e ações em circulação ou uma consulta rápida. Clica na categoria para consultar a fonte. As cotações em euros usam o câmbio EUR/USD disponível. A categoria é independente da pertença ao índice. A posição por dimensão compara empresas do mesmo setor e categoria. As setas continuam a medir o setor completo.</p>
<p>ATR 14 (%) mede a amplitude diária pelo método de Wilder, em percentagem do preço. O potencial em ATR divide o potencial percentual pelo ATR percentual e indica a distância ao alvo em unidades de volatilidade. Um valor alto pode significar um alvo mais distante. O ganho/risco compara a distância ao alvo com a distância ao stop. Cada limite (&gt; 1, ≥ 1,5 ou ≥ 2) exige um alvo acima do preço e um stop inferior. O volume diário corresponde à última sessão considerada fechada. A seta compara esse volume com a média das 10 sessões anteriores, excluindo o próprio dia. A cotação pode ser mais recente. O volume do dia entra a partir das 16h30 de Nova Iorque nos EUA e das 18h00 de Paris na Europa. Sem 10 sessões anteriores ou com média nula, a variação fica indisponível. O montante negociado é uma aproximação pelo fecho ajustado vezes o volume.</p>
<p>A Watch List abre com todas as ações marcadas. Podes ativar os filtros sem apagar as escolhas. A caixa mostra sempre a lista completa. O retorno YTD é a média simples dos retornos disponíveis no ano da referência, na moeda de cada ação, com o mesmo peso para todas. As datas das últimas cotações podem variar. A diferença compara essa média com o SPY em pontos percentuais. O sino compara decisões válidas ao carregar a página ou atualizar uma ação externa. Os avisos ficam neste navegador até serem lidos. O filtro de índice inclui a lista fixa. Limpa os filtros para voltar ao universo completo.</p>
<p>As barras comparam o mês anterior com o atual. Passa o cursor sobre as barras para consultar as contagens por categoria. Um travessão indica dados indisponíveis. A percentagem de compra serve para ordenar. A média e o número de opiniões servem para confirmar a Compra forte. A coluna dos analistas indica a opinião mais votada no período atual. Em caso de empate, mostra cada opinião empatada. A classificação automática continua a usar a média de consenso.</p>
<p>Potencial bruto = (alvo técnico ÷ preço − 1) × 100. O alvo vem da formação ou do máximo das últimas 252 sessões disponíveis. Um máximo anterior pode estar acima do preço mesmo em Venda. Valores negativos indicam queda. O travessão indica dados insuficientes ou ausência de alvo. Sem prazo, custos, impostos ou efeito cambial. Não há garantia de lucro.</p>
<p>Cada setor mostra até 10 ações, primeiro as de Compra forte e depois as de Compra, pela ordem indicada. Os filtros de coluna combinam-se entre si e com os restantes filtros. A ordenação escolhida muda só a apresentação das linhas. Os valores em falta ficam no fim. O navegador guarda a ordem e os filtros de coluna. As caixas contam os sinais que passam nos filtros. As ações ★ da lista fixa aparecem sempre, mesmo fora das dez primeiras. A seta mede lugares ganhos ou perdidos entre todas as ações analisadas do setor, incluindo entradas e saídas. A sessão de referência segue o calendário do SPY. Os totais incluem ações fora do índice. YTD mede a variação desde o último fecho do ano anterior até à última sessão comum. Cada caixa compara os fechos ajustados do ETF setorial e do SPY, que acompanha o S&amp;P 500. A diferença é expressa em pontos percentuais (p.p.). A comparação de cada ação usa a rentabilidade na sua moeda local. Seleciona uma linha para ver os indicadores.</p></details></dialog><p id=info></p><div id=estado role=status style="margin:12px 0;line-height:1.6"></div><h2 style="margin:8px 0">Setores</h2><div class=g id=sec></div>
<button id=watch></button><small id=memoria role=status></small>
<dialog id=ficha><form method=dialog><button>Fechar ×</button></form><div id=corpo></div></dialog>
<h2 id=tit></h2><div class="guia"><span id=referencia></span>　<b class="subiu">↑ Subiu</b>　<b class="desceu">↓ Desceu</b>　= Manteve　— Sem comparação</div><div class="filtros"><div><div id=caps role="group" aria-label="Capitalizações, seleção múltipla"></div><small>Podes combinar várias categorias. Escolhe «Todas» para retirar o filtro.</small></div><label><input type="checkbox" id="minGR1" autocomplete="off"> Ganho/risco &gt; 1</label><label><input type="checkbox" id="minGR15" autocomplete="off"> Ganho/risco ≥ 1,5</label><label><input type="checkbox" id="minGR" autocomplete="off"> Ganho/risco ≥ 2</label>
<select id=universo aria-label="Índice ou combinação de índices"><option value="msci+ftse100+600" selected>MSCI World (amostra) + FTSE 100 + S&amp;P 600</option><option value="todos">Todos os índices</option><option value="500">S&amp;P 500</option><option value="400">S&amp;P 400</option><option value="600">S&amp;P 600</option><option value="ftse100">FTSE 100</option><option value="msci">MSCI World (proxy)</option><option value="500+ftse100">S&amp;P 500 + FTSE 100</option><option value="500+msci">S&amp;P 500 + MSCI</option><option value="ftse100+msci">FTSE 100 + MSCI</option></select>
<button id=limpar>Limpar filtros</button><small id=cobertura></small></div>
<div class="controlo"><button id="exportar" disabled>Exportar CSV</button><div id=prioridades></div><button id=resetOrdem>Ordem inicial</button><details><summary>Filtrar colunas</summary>
<select id=campoFiltro aria-label="Escolher coluna"></select> <span id=valoresFiltro></span> <button id=aplicarFiltro>Aplicar filtro</button><small id=erroFiltro class=n></small></details></div>
<div id=ativos></div><small class=instrucoes>Clica nos títulos pela ordem de prioridade. Novo clique inverte a seta. Usa × para remover um critério. As posições e as setas diárias mantêm o ranking do setor.</small>
<div id=legendaVotos></div><div id=chaveDec><b>Como se decide</b> · As colunas a verde mostram a decisão e os seus critérios. Os pontos somam os 7 indicadores, a tendência e a formação.<br><b>Venda</b> ≤ −3　 <b>Manter</b> −2 a 2　 <b>Compra</b> ≥ 3　 <b>Compra forte</b> ≥ 7 com confirmação dos analistas.</div>
<details id=dados><summary id=resDados></summary><div id=listaDados></div></details>
<label><input type=checkbox id=verCapital> Mostrar capitalização em milhares de milhões de USD</label>　<button id=filtrarWatch hidden>Aplicar filtros à Watch List</button> <button id=abrirSetor hidden></button> <span id=infoCap></span><div id=tab></div><div id=det></div>
<script>const D=__RESUMO__;const $=i=>document.getElementById(i),e=x=>String(x??'—').replace(/[&<>"]/g,m=>'&#'+m.charCodeAt(0)+';'),pc=x=>x==null?'—':`<span class=${x>=0?'p':'n'}>${x.toFixed(1)}%</span>`;
function fmtYtd(x,unidade='%'){
 if(!Number.isFinite(x))return '—';
 return `<b class="${x<0?'n':x>0?'p':''}">${x>0?'+':''}${x.toFixed(2).replace('.',',')}${unidade}</b>`
}
$('info').innerHTML=(D.demo?'<b class=n>DEMONSTRAÇÃO · Todos os valores e sinais são fictícios.</b> ':'')+`S&amp;P 500 (SPY) YTD · ${fmtYtd(D.sp)}. Regras automáticas; não é aconselhamento financeiro.`;
const estado=$('estado');
estado.innerHTML='<b>'+D.analisadas+' de '+D.total+' ações analisadas</b> · Atualizado em '+e(D.gerado);
for(const s of D.setores){const d=document.createElement('div');d.className='c';d.innerHTML=`<b>${e(s.nome)}</b><br>Setor (${e(s.etf)}) YTD · ${fmtYtd(s.ytd)}<br>S&amp;P 500 (SPY) YTD · ${fmtYtd(s.referencia)}<br>Diferença · ${fmtYtd(s.rel,' p.p.')}<br><span class="batem">${s.batem==null?'Comparação indisponível':s.batem+' ações superam o setor'}</span><br><span class="sinais"><b>Compra forte · ${s.fortes}</b><br>Compra · ${s.compras}</span>`;d.onclick=()=>mostrar(s.nome);$('sec').appendChild(d)}
const setoresPT={'Information Technology':'Tecnologia','Energy':'Energia','Materials':'Materiais','Industrials':'Indústria','Consumer Discretionary':'Consumo discricionário','Consumer Staples':'Consumo básico','Health Care':'Saúde','Financials':'Finanças','Communication Services':'Comunicações','Utilities':'Serviços públicos','Real Estate':'Imobiliário'};
setoresPT.Outro='Sem setor identificado';
const cores=Object.fromEntries(Object.keys(setoresPT).map((k,i)=>[k,['#335ac7','#b85b08','#8d45af','#53647a','#ba367a','#648016','#007f73','#1476a9','#704acb','#9a7500','#9b4430','#657888'][i]]));
D.setores.forEach((s,i)=>{const c=$('sec').children[i];if(c.style)c.style.borderLeft="6px solid "+cores[s.nome];c.firstElementChild.textContent=setoresPT[s.nome];c.onclick=()=>{D.pedido=s.nome}});
$('watch').innerHTML='<b>☑ Watch List</b><br>A carregar ações…';
$('sec').prepend($('watch'));
$('watch').onclick=()=>{D.pedido='watch'};

$('tit').textContent='A carregar ações…';
</script><script>Object.assign(D,__DADOS__);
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
 const card=$('sec').children[i+1];card.onclick=()=>mostrar(s.nome);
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
const iniciais=lista.map(a=>a.t);
let watch=new Set(iniciais);
const avisoLocal=()=>{$('memoria').textContent='Armazenamento indisponível. As alterações só se mantêm enquanto esta página estiver aberta.'};
try{
 const atual=localStorage.getItem(chave);
 const guardada=JSON.parse(atual??localStorage.getItem('sp500.watch.v1.'+ambienteWatch)??'[]');
 if(Array.isArray(guardada)){
  const validas=guardada.filter(t=>typeof t==='string'&&t.length);
  // Importar uma única vez. Uma seleção vazia guardada também é válida.
  watch=new Set(atual===null?[...iniciais,...validas]:validas);
  if(atual===null)localStorage.setItem(chave,JSON.stringify([...watch]));
 }
}catch{avisoLocal()}
let usarFiltrosWatch=false;
$('filtrarWatch').onclick=()=>{usarFiltrosWatch=!usarFiltrosWatch;render()};
function contador(){
 const grupo=D.acoes.filter(a=>watch.has(a.t));
 const ano=(D.sessao||D.data||'').slice(0,4);
 const val=grupo.filter(a=>Number.isFinite(a.ytd)&&a.data?.startsWith(ano));
 const media=val.length?val.reduce((x,a)=>x+a.ytd,0)/val.length:null;
 const dif=media!=null&&Number.isFinite(D.sp)?media-D.sp:null;
 const total=dec=>grupo.filter(a=>a.decisao===dec).length;
 const acima=media==null?'Sem retornos comparáveis':val.filter(a=>a.ytd>media).length+' acima da média';
 $('watch').innerHTML=`<b>☑ Watch List · ${grupo.length}</b><br>Média YTD · ${fmtYtd(media)}<br>S&amp;P 500 (SPY) YTD · ${fmtYtd(D.sp)}<br>Diferença · ${fmtYtd(dif,' p.p.')}<br>${acima}<br><b>Compra forte · ${total('Compra forte')}</b><br>Compra · ${total('Compra')}<small>YTD disponível · ${val.length}/${grupo.length}${watch.size>grupo.length?' · '+(watch.size-grupo.length)+' fora da análise':''}</small>`
}
function marcar(t,ativo){
 if(ativo)watch.add(t);else watch.delete(t);
 salvarExterna(D.acoes.find(a=>a.t===t));
 try{localStorage.setItem(chave,JSON.stringify([...watch]))}catch{avisoLocal()}
 atualizarAvisos(t);contador();
 if(modo==='watch'&&!$('q').value.trim())render();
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
$('legendaVotos').innerHTML='<b>Analistas</b>'+nomesVotos.map((nome,i)=>'<span><i style="background:'+coresVotos[i]+'"></i>'+nome+'</span>').join('');
function barras(a){
 const pares=[a.anterior,a.votos];
 const totais=pares.map(v=>v?v.reduce((s,n)=>s+n,0):0);
 const escala=Math.max(...totais);
 if(!escala)return '<small>Sem dados</small>';
 const cores=coresVotos;
 const nomes=nomesVotos;
 const meses=D.meses;
 const desc=pares.map((v,j)=>meses[j]+' '+(v?nomes.map((n,i)=>n+' '+v[i]).join(', '):'sem dados')).join('. ');
 const txt=(x,y,t,cor='#f5f8fb',al='middle',peso=500)=>`<text x="${x}" y="${y}" fill="${cor}" text-anchor="${al}" font-weight="${peso}">${t}</text>`;
 let svg='<rect width="66" height="64" rx="6" fill="#19232e"/>';
 pares.forEach((v,j)=>{
  const x=7+j*29;
  let y=49-35*totais[j]/escala;
  svg+=txt(x+11.5,60,meses[j],'#dce6ed')+(v?'':txt(x+11.5,y-3,'—','#fff','middle',700));
  if(!v)return;
  v.forEach((n,i)=>{
   if(!n)return;
   const h=35*n/escala;
   svg+=`<rect x="${x}" y="${y}" width="23" height="${h}" fill="${cores[i]}"/>`;
   if(h>=13)svg+=txt(x+11.5,y+h/2+3.5,n,'#0c1720','middle',700);
   y+=h;
  });
 });
 return `<div class="analiseVotos" role="button" tabindex="0" aria-label="Empresa e notícias de ${e(a.t)}" title="${e(desc)} · Abrir empresa e notícias"><svg xmlns="http://www.w3.org/2000/svg" width="66" height="64" viewBox="0 0 66 64" role="img" aria-label="${e(desc)}"><title>${e(desc)}</title>${svg}</svg><div>${apoioAnalistas(a)}${a.votos?consenso(a):'Mês atual sem dados'}</div></div>`;
}
function consenso(a){
 const v=a.votos;
 if(!Array.isArray(v)||v.length!==5||!v.every(n=>Number.isInteger(n)&&n>=0)||!v.some(Boolean))return 'Sem dados';
 const maximo=Math.max(...v);
 const lideres=['Compra forte','Compra','Manter','Venda','Venda forte'].filter((_,i)=>v[i]===maximo);
 return lideres.map(nome=>'<b>'+nome+'</b>').join('<br>');
}
const colunas=[
 // Identificação & Ranking
 ['pos','# setor','num'],['t','Ação','texto'],['setor','Setor','cat'],['capGrupo','Capitalização','cat'],
 // Sinal & Horizonte
 ['decisao','Decisão','cat'],['prazo','Prazo','cat'],['pontos','Pontos','num'],['tendencia','Tendência','cat'],['formacao','Formação','cat'],
 // Preço, Alvo & Avaliação
 ['preco','Preço','num'],['alvo','Alvo','num'],['potencial','Potencial de lucro (%)','num'],['avaliacao','Avaliação','cat'],['rr','G/R','num'],
 // Risco & Liquidez
 ['atrPct','ATR 14 (%)','num'],['ajustado','Potencial em ATR','num'],['vol20','Volume médio (20 sessões)','num'],['volume','Volume diário','num'],['varVol','Δ vol. (%)','num'],
 // Fundamentos & Consenso
 ['fin','Situação financeira','cat'],['apoio','Analistas (%)','num'],
 // Performance Relativa
 ['ytd','YTD (%)','num'],['supera','Supera setor','cat']];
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
function campo(a,k){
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
function cabecalhos(){
 const botao=k=>{
  const i=criterios.findIndex(o=>o.k===k);
  const nome=config.get(k)[1];
  if(k==='pos')return '<button type="button" class="ordenar" data-chave="pos" title="Ordenar por posição no setor"># setor <strong>Δ diário</strong></button>';
  const seta=i<0?'↕':(criterios[i].d===1?'↑':'↓')+(i+1);
  return `<button type="button" class="ordenar" data-chave="${k}" title="Ordenar por ${nome} · clicar de novo para inverter">${nome} <b>${seta}</b></button>`
 };
 return ['pos','t','decisao','pontos','tendencia','formacao','apoio','rr','potencial','capGrupo','preco','alvo','fin','avaliacao','atrPct','ajustado','volume','ytd','supera'].map(k=>'<th>'+botao(k)+(k==='decisao'?'<br>'+botao('prazo'):k==='apoio'?'<small>Compra + Compra forte</small>':k==='volume'?'<br>'+botao('varVol')+'<small>vs. 10 sessões</small>':'')+'</th>').join('')
}
function cumpre(a){
 return condicoes.every(({k,de,ate})=>{
  const x=campo(a,k),tipo=config.get(k)[2];
  if(tipo==='cat')return (x??'Sem dados')===de;
  if(tipo==='texto')return (a.t+' '+a.nome).toLowerCase().includes(de.toLowerCase());
  return Number.isFinite(x)&&(!de||x>=Number(de))&&(!ate||x<=Number(ate))
 })
}
function pintarCriterios(){
 $('prioridades').innerHTML=criterios.length?criterios.map(({k,d},i)=>`<button data-retirar="${i}" title="Retirar este critério">${i+1}. ${config.get(k)[1]} ${d===1?'↑':'↓'} ×</button>`).join(''):'Ordem inicial · Decisão → G/R → Potencial em ATR → Prazo → Analistas';
 $('ativos').innerHTML=condicoes.map(({k,de,ate},i)=>`<button data-apagar="${i}">${config.get(k)[1]} · ${e(config.get(k)[2]==='num'?(de||'−∞')+' a '+(ate||'+∞'):de)} ×</button>`).join('');
 for(const b of $('prioridades').querySelectorAll('button'))b.onclick=()=>{criterios.splice(+b.dataset.retirar,1);guardarVista();render()};
 for(const b of $('ativos').querySelectorAll('button'))b.onclick=()=>{condicoes.splice(+b.dataset.apagar,1);guardarVista();filtrar()};
}
$('campoFiltro').innerHTML=colunas.map(([k,n])=>`<option value="${k}">${n}</option>`).join('');
$('campoFiltro').value='decisao';
function editorFiltro(){
 const k=$('campoFiltro').value,tipo=config.get(k)[2];
 const opcoes=[...new Set(D.acoes.map(a=>campo(a,k)??'Sem dados'))].sort(alfabetica.compare);
 $('valoresFiltro').innerHTML=tipo==='cat'?'<select id="de" aria-label="Valor">'+opcoes.map(x=>'<option>'+e(x)+'</option>').join('')+'</select>':
 tipo==='num'?'<input id="de" type="number" step="any" placeholder="Mínimo" aria-label="Mínimo"><input id="ate" type="number" step="any" placeholder="Máximo" aria-label="Máximo">':'<input id="de" placeholder="Nome ou símbolo" aria-label="Nome ou símbolo">';
 const f=condicoes.find(c=>c.k===k);
 if(f){$('de').value=f.de;if(tipo==='num')$('ate').value=f.ate}
 $('erroFiltro').textContent='';
}
$('campoFiltro').onchange=editorFiltro;editorFiltro();
$('aplicarFiltro').onclick=()=>{
 const k=$('campoFiltro').value,numero=config.get(k)[2]==='num';
 const de=$('de').value.trim(),ate=numero?$('ate').value.trim():'';
 if((!de&&!ate)||(numero&&((de&&ate&&+de>+ate)||!$('de').checkValidity()||!$('ate').checkValidity()))){
  $('erroFiltro').textContent='Indica um valor ou um intervalo válido.';return;
 }
 condicoes=condicoes.filter(c=>c.k!==k);condicoes.push({k,de,ate});guardarVista();filtrar();editorFiltro()
};
$('resetOrdem').onclick=()=>{criterios=[];guardarVista();render()};
const caps=['Todas','Mega Cap','Large Cap','Mid Cap','Small Cap','Sem dados'];
const capsAtivas=new Set(['Mega Cap','Large Cap','Mid Cap']);
const capAtiva=nome=>nome==='Todas'?capsAtivas.size===0:capsAtivas.has(nome);
const incluirCap=a=>!capsAtivas.size||capsAtivas.has(a.capGrupo||'Sem dados');
function alternarCap(nome){
 if(nome==='Todas')capsAtivas.clear();
 else if(capsAtivas.has(nome))capsAtivas.delete(nome);
 else capsAtivas.add(nome);
 if(capsAtivas.size===caps.length-1)capsAtivas.clear();
 filtrar()
}
function passa(a,ignorarCap=false){
 if(!cumpre(a))return false;
 return (ignorarCap===true||incluirCap(a))&&
 (!minimoGR||(Number.isFinite(a.rrReal)&&(minimoGR===1?a.rrReal>1:a.rrReal>=minimoGR)))&&
 (!$('universo').value||$('universo').value==='todos'||$('universo').value.split('+').some(ix=>(a.indices||[String(a.origemIndice)]).includes(ix))||a.lista)
}
function capital(a,detalhada=false){
 const nome=a.capGrupo;
 if(!nome)return detalhada?e(a.fonteCap):'<span title="'+e(a.fonteCap)+'">Sem dados</span>';
 if(!detalhada)return `<span title="${num(a.capUSD/1e9)} mil M USD · ${e(a.fonteCap)}" class="cap cat${caps.indexOf(nome)}">${nome}</span>${$('verCapital').checked?'<small>'+num(a.capUSD/1e9)+' mil M USD</small>':''}`;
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
 for(const b of $('caps').querySelectorAll('button'))b.setAttribute('aria-pressed',String(capAtiva(b.nomeCap)));
 for(const a of D.acoes)a.selecionada=false;
 D.setores.forEach((s,i)=>{
  const grupo=D.acoes.filter(a=>a.setor===s.nome&&passa(a)).sort(comparar);
  const compras=grupo.filter(a=>['Compra forte','Compra'].includes(a.decisao));
  for(const a of compras.slice(0,10))a.selecionada=true;
  for(const a of grupo)if(a.lista)a.selecionada=true;
  const card=$('sec').children[i+1];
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
$('universo').value='msci+ftse100+600';
$('universo').onchange=filtrar;
$('limpar').onclick=()=>{sequencia++;$('resultadosYahoo').textContent='';condicoes=[];minimoGR=0;sincronizarGR();guardarVista();editorFiltro();capsAtivas.clear();$('universo').value='todos';$('q').value='';filtrar()};
$('universo').hidden=false;
$('cobertura').textContent='Universo carregado · '+[...new Set(D.acoes.flatMap(a=>a.indices||[a.origemIndice]).filter(Boolean))].map(x=>({ftse100:'FTSE 100',msci:'MSCI World (amostra)'}[x]||'S&P '+x)).join(', ')+' + lista fixa';
function mostrar(id){usarFiltrosWatch=false;sequencia++;$('resultadosYahoo').textContent='';setorInteiro=false;modo=id;$('q').value='';render()}
let linhasCSV=[];
function csvTabela(linhas){
 const sim=x=>x?'Sim':'Não';
 const cab=['Watch List','Posição no setor','Variação diária da posição','Símbolo','Empresa','Lista fixa','Índice','Decisão','Prazo','Compra + Compra forte (%)','Opinião mais votada',
 ...D.meses.flatMap(m=>nomesVotos.map(n=>m+' · '+n)),
 'Potencial de lucro (%)','Avaliação','Upside consenso (%)','Capitalização','Ganho/risco','ATR 14 (%)','Potencial em ATR','Data do volume','Volume diário','Média das 10 sessões anteriores','Variação do volume (%)','Volume diário médio (20 sessões)','Montante médio diário (20 sessões)','Setor','Situação financeira','Receitas · variação homóloga (%)','Alertas financeiros','Pontos','Preço','Moeda','Alvo','Origem do alvo','Formação','Tendência','YTD (%)','Supera setor','Capitalização (USD)','Fonte da capitalização'];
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
  return linha([sim(watch.has(a.t)),a.pos,dif,a.t,a.nome,sim(a.lista),a.origemIndice?(typeof a.origemIndice==='number'?'S&P '+a.origemIndice:a.origemIndice==='ftse100'?'FTSE 100':a.origemIndice==='msci'?'MSCI World':String(a.origemIndice)):'',a.decisao,a.prazo,percentual(a.apoio),lider,
    ...(a.anterior||Array(5).fill(null)),...(a.votos||Array(5).fill(null)),
    a.potencial,a.avaliacao,a.upsideAnalistas,a.capGrupo,a.rr,a.atrPct,a.ajustado,a.dataVol,a.volume,a.baseVol,a.varVol,a.vol20,a.valor20,setoresPT[a.setor],a.fin.estado,percentual(a.fin.vendas),a.fin.riscos.length,a.pontos,a.preco,a.moeda,a.alvo,a.origem,a.formacao,a.tendencia,a.ytd,a.supera==null?null:sim(a.supera),a.capUSD,a.fonteCap])
 });
 return String.fromCharCode(65279)+[linha(cab),...linhasTexto].join(String.fromCharCode(13,10))
}
$('exportar').onclick=()=>{
 if(!linhasCSV.length)return;
 const ficheiro=new Blob([csvTabela(linhasCSV)],{type:'text/csv;charset=utf-8'});
 const link=document.createElement('a');
 link.href=URL.createObjectURL(ficheiro);
 link.download='Acoes_'+($('q').value.trim()?'Pesquisa':(setoresPT[modo]||modo)).replaceAll(' ','_')+'_'+D.data+'.csv';
 document.body.appendChild(link);link.click();link.remove();
 setTimeout(()=>URL.revokeObjectURL(link.href),30000)
};
let setorInteiro=false;
$('verCapital').checked=false;
$('verCapital').onchange=render;
$('abrirSetor').onclick=()=>{setorInteiro=!setorInteiro;render()};
function pts(x){return x==null?'—':x>0?'+'+x:String(x)}
function cobertura(l){
 const campos={'Preço':a=>a.preco,'Decisão técnica':a=>a.pontos,'Capitalização':a=>a.capGrupo,'Alvo técnico':a=>a.alvo,'Ganho/risco':a=>a.rr,'Volume diário':a=>a.volume,'Variação do volume':a=>a.varVol,'Receitas':a=>a.fin?.receita,'Lucro':a=>a.fin?.lucro,'Votos dos analistas':a=>a.apoio,'Alvo dos analistas':a=>a.alvoA,'YTD':a=>a.ytd};
 $('resDados').textContent='Cobertura dos dados · '+l.filter(a=>a.capGrupo).length+' de '+l.length+' com capitalização na tabela';
 $('listaDados').innerHTML=Object.entries(campos).map(([k,f])=>{
 const faltam=l.filter(a=>f(a)==null);
 const titulo=e(k)+' · '+(l.length-faltam.length)+'/'+l.length;
 return faltam.length?'<details><summary>'+titulo+'</summary>'+faltam.map(a=>e(a.t)).join(', ')+'</details>':'<div>'+titulo+'</div>'
 }).join('');
}
function render(){
 pintarCriterios();

 const q=termoBusca($('q').value)||normalizarBusca($('q').value);
 const emSetor=!!setoresPT[modo]&&!q;
 const emWatch=modo==='watch'&&!q,livre=emWatch&&!usarFiltrosWatch;
 $('watch').setAttribute?.('aria-pressed',String(emWatch));
 $('filtrarWatch').hidden=!emWatch;
 $('filtrarWatch').textContent=livre?'Aplicar filtros à Watch List':'Mostrar toda a Watch List';
 $('abrirSetor').hidden=!emSetor;
 $('abrirSetor').textContent=setorInteiro?'Ver seleção do setor':'Ver todas as empresas do setor';
 const universoCap=q||livre?D.acoes:D.acoes.filter(a=>passa(a,true));
 const base=universoCap.filter(a=>q?corresponde(a,q):
 modo==='watch'?watch.has(a.t):modo==='lista'?a.lista:modo==='todos'||(modo==='sel'?a.selecionada:modo===a.setor&&(a.selecionada||setorInteiro)));
 for(const b of $('caps').children){
  const universo=emSetor&&!setorInteiro?universoCap.filter(a=>a.setor===modo):base;
  const alvo=universo.filter(a=>b.nomeCap==='Todas'||(a.capGrupo||'Sem dados')===b.nomeCap);
  const total=emSetor&&!setorInteiro?alvo.sort(comparar).filter(a=>a.decisao.startsWith('Compra')).slice(0,10):alvo;
  b.textContent=b.nomeCap+' · '+(total.length+(total===alvo?0:alvo.filter(a=>a.lista&&!total.includes(a)).length))
 }
 const l=base.filter(a=>q||livre||passa(a)).sort((a,b)=>(q?Number(b.t===q)-Number(a.t===q):0)||compararVista(a,b));
 cobertura(l);
 $('infoCap').textContent=livre?'Lista completa · filtros suspensos':q?'Pesquisa em todas as ações · filtros suspensos':(emSetor&&!setorInteiro?'Até 10 compras e lista fixa. ':'')+(!capsAtivas.size?'':[...capsAtivas].join(' + ')+' · '+l.length+' nesta vista de '+D.acoes.filter(incluirCap).length+' no total.');

 linhasCSV=l;
 $('exportar').disabled=!l.length;
 $('exportar').textContent='Exportar CSV ('+l.length+')';
 $('tit').textContent=(q?'Pesquisa':({watch:'Watch List',lista:'★ Lista fixa',sel:'Compra forte, compra e lista fixa',todos:'Todas as ações'}[modo]||setoresPT[modo]))+' · '+l.length+(emWatch&&usarFiltrosWatch?' de '+D.acoes.filter(a=>watch.has(a.t)).length:'');
 if($('det').dataset)$('det').dataset.ativo='';
 $('det').innerHTML='';
 $('tab').innerHTML=l.length?'<table><colgroup><col style="width:2.000000%"><col style="width:4.000000%"><col style="width:8.095238%"><col style="width:5.619048%"><col style="width:3.619048%"><col style="width:5.047619%"><col style="width:6.190476%"><col style="width:7.428571%"><col style="width:3.523810%"><col style="width:4.857143%"><col style="width:5.047619%"><col style="width:4.476190%"><col style="width:4.476190%"><col style="width:6.857143%"><col style="width:6.095238%"><col style="width:4.000000%"><col style="width:4.380952%"><col style="width:5.619048%"><col style="width:4.476190%"><col style="width:4.190476%"></colgroup><thead><tr><th>☑</th>'+cabecalhos()+'</tr></thead><tbody>'+l.map(a=>`<tr class="${a.decisao==='Venda'?'venda':''}" style="--cor:${cores[a.setor]||'#657888'}" data-t="${e(a.t)}"><td><input type=checkbox aria-label="Watch List ${e(a.t)}" ${watch.has(a.t)?'checked':''}><td>${posicao(a)}<td><b>${a.lista?'<span class=fav>★</span> ':''}${e(a.t)}</b><small>${e(setoresPT[a.setor]||a.setor)}</small><small class="empresa" title="${e(a.nome)}">${e(a.nome)}${a.indice?' · '+(typeof a.origemIndice==='number'?'S&amp;P '+a.origemIndice:a.origemIndice==='ftse100'?'FTSE 100':a.origemIndice==='msci'?'MSCI World':e(a.origemIndice)):a.externa?' · Yahoo Finance':a.adicional?' · Análise adicional':' · Lista fixa'}</small>${a.externa?'<small>Externa · '+e(a.data)+'</small>':''}<td><b class="${a.decisao.startsWith('Compra')?'p':''}">${a.decisao}</b>${prazo(a)}<td>${pts(a.pontos)}${a.serie?'<small class="notaPt">Indic. '+pts(a.ind.reduce((n,i)=>n+i[2],0))+'</small>':''}<td>${e(a.tendencia)} ${a.serie?'<small>'+pts(({Alta:2,Baixa:-2,Lateral:0})[a.tendencia])+' pts</small>':''}<td>${e(a.formacao)} ${a.serie?'<small>'+pts(a.pontosFormacao)+' pts</small>':''}<td>${barras(a)}<td>${num(a.rr)}<td>${pct(a.potencial)}<td class="campoCap">${capital(a)}<td>${num(a.preco)} ${a.moeda}<td title="${e(a.origem)}">${num(a.alvo)}<small>${a.alvo?(alvoForm(a)?'Formação':'Máx. 52 sem.'):''}</small><td class="campoFin">${etiqueta(a)}<td><b class="${a.avaliacao==='Subvalorizada'?'p':a.avaliacao==='Sobrevalorizada'?'n':''}">${a.avaliacao==='Subvalorizada'?'Subvaloriz.':e(a.avaliacao||'Sem dados')}</b><small>${a.upsideAnalistas!=null?'Consenso '+pct(a.upsideAnalistas):''}</small><td>${a.atrPct==null?'—':num(a.atrPct)+'%'}<td>${num(a.ajustado)}<td>${volumeDiario(a)}<td>${pc(a.ytd)}<td>${a.supera==null?'—':a.supera?'Sim':'Não'}</tr>`).join('')+'</tbody></table>':modo==='watch'&&!q?(watch.size?'Nenhuma ação marcada corresponde aos filtros. Usa «Limpar filtros» para ver a lista completa.':'Marca uma ação em Todas as ações para a veres aqui.'):'Sem resultados.';
 if(modo==='watch'&&!q){
  for(const t of watch)if(!D.acoes.some(a=>a.t===t)){
   const b=document.createElement('button');b.textContent=t+' · Fora da análise · Remover';b.onclick=()=>marcar(t,false);$('tab').appendChild(b)
  }
 }

 for(const b of $('tab').querySelectorAll('button.ordenar'))b.onclick=()=>ordenarPor(b.dataset.chave);
 for(const r of $('tab').querySelectorAll('tbody tr')){
  const t=r.dataset.t, check=r.querySelector('input');
  check.onchange=()=>marcar(t,check.checked);
  r.onclick=ev=>{
   if(ev.target.closest('td')===check.parentElement)return;
   if(ev.target.closest('.campoFin,.campoCap,.analiseVotos'))ficha(D.acoes.find(a=>a.t===t));else detalhe(t)
  }
 }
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
function leituraTecnica(a){
 if(!a.serie)return '<div class="motivo">Ainda não há 210 sessões válidas para calcular a decisão técnica.</div>';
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
 <p><b>Tendência e formação</b> · ${direcao} ${pad}</p>${analistas}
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
 const [cal,c,k,vol]=JSON.parse(el.textContent);
 prepararGrafico(a,D.calendarios[cal],c,k,vol);
}
function prepararGrafico(a,datas,c,k,vol){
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
 let obv=0;
 a.graf=[datas,c,ema(c,2/21),media(c,50),media(c,200),macd,ema(macd,.2),rsi,k,media(k,3),
 vol.map(x=>x/1e6),vol.map((x,i)=>(obv+=Math.sign(dif[i])*x)/1e6),sub(media(c,10),media(c,30)).map((v,i)=>v==null||!media(c,30)[i]?null:100*v/media(c,30)[i]),c.map((x,i)=>i<10?null:x-c[i-10])];
}
function detalhe(t){
 const a=D.acoes.find(x=>x.t===t);
 const box=$('det');
 if(box.dataset)box.dataset.ativo=t;
 if(historico(a)===false){box.textContent=document.readyState==='loading'?'A carregar o histórico de '+t+'…':'Histórico indisponível';box.scrollIntoView();return}
 box.innerHTML=`<button id="sair" style="float:right">Fechar ×</button><h2>${e(t)} · ${e(a.nome)}</h2><button id="abrirFin">Empresa, notícias e riscos</button>`;
 if(!a.graf)box.insertAdjacentHTML('beforeend','<p>'+e(a.formacao)+' · '+e(a.data)+'</p>');
 else box.insertAdjacentHTML('beforeend',`
 <p><b>Fecho ajustado · ${num(a.preco)} ${a.moeda}</b> ${prazo(a)}</p>
 ${leituraTecnica(a)}
 ${temas2027Bloco(a)}
 <p id="prazos">${[3,6,12,24].map(m=>'<button data-m="'+m+'">'+m+' meses</button>').join('')}
 <label><input type=checkbox id=medias checked> Médias</label> <label><input type=checkbox id=linhas checked> Formação e níveis</label></p>
 <div id=leitura></div><div id=precoGraf></div>
 <label>Indicador <select id=indicador>${['MACD e sinal','RSI 14','Estocástico K e D','Volume (milhões)','OBV (milhões)','PPO 10−30 (%)','Momento 10'].map((x,i)=>'<option value="'+i+'">'+x+'</option>').join('')}</select></label>
 <div id=indicGraf></div><p>Passa o cursor para consultar uma sessão. Clica no preço ou nas barras dos analistas para ver a empresa e as notícias. A formação a roxo usa máximos e mínimos das últimas 120 sessões. O período escolhido altera apenas a janela de visualização.</p>
 ${justificacao(a)}<div class="nota"><b>${padrao(a)}</b> ${!a.serie?'':explica[a.formacao]||'Rutura de um intervalo de 40 sessões. Projeta-se a altura do retângulo na direção da rutura.'}
 ${a.alvo&&!alvoForm(a)?'<p>Referência alternativa · '+e(a.origem)+' · '+num(a.alvo)+' '+a.moeda+' ('+pct(a.potencial)+')</p>':''}
 <p>Stop técnico ${num(a.stop)} ${a.stop?a.moeda:''} · Ganho/risco ${num(a.rr)} · Alvo médio dos analistas ${num(a.alvoA)} ${a.alvoA?a.moeda:''}</p></div>
 <table><thead><tr><th>Indicador<th>Última sessão<th>Sinal</tr></thead><tbody>${a.ind.map(i=>`<tr><td>${i[0]}<td>${i[1]}<td class=${i[2]<0?'n':'p'}>${i[2]>0?'Favorável':i[2]<0?'Desfavorável':'Neutro'}</tr>`).join('')}</tbody></table>
 ${D.demo?'':'<p><a target=_blank rel=noopener href="https://finance.yahoo.com/quote/'+encodeURIComponent(t)+'/analysis/">Consultar analistas</a></p>'}`);
 box.insertAdjacentHTML('beforeend','<h3>Recomendações dos analistas</h3>'+barras(a));
 $('sair').onclick=()=>{box.innerHTML='';const linha=Array.from($('tab').querySelectorAll('tbody tr')).find(r=>r.dataset.t===t);(linha||$('tit')).scrollIntoView({block:'center'})};
 $('abrirFin').onclick=()=>ficha(a);
 for(const b of box.querySelectorAll('.analiseVotos'))b.onclick=()=>ficha(a);
 if(a.graf){
  let meses=6;
  const atualizar=()=>grafico(a,meses);
  for(const b of $('prazos').querySelectorAll('button'))b.onclick=()=>{meses=+b.dataset.m;atualizar()};
  for(const id of ['indicador','medias','linhas'])$(id).onchange=atualizar;
  atualizar();
 }
 box.scrollIntoView()
}
function grafico(a,meses){
 for(const b of $('prazos').querySelectorAll('button'))b.setAttribute('aria-pressed',String(+b.dataset.m===meses));
 const g=a.graf, fim=g[0].length-1, inicio=new Date(a.data+'T00:00:00Z');
 inicio.setUTCMonth(inicio.getUTCMonth()-meses);
 const ini=Math.max(0,g[0].findIndex(d=>d>=inicio.toISOString().slice(0,10))), n=fim-ini;
 const nomes=['Data','Fecho ajustado','EMA 20','SMA 50','SMA 200','MACD','Sinal','RSI','%K','%D','Volume M','OBV M','PPO (%)','Momento'];
 const preco=$('medias').checked?[1,2,3,4]:[1], ind=[[5,6],[7],[8,9],[10],[11],[12],[13]][+$('indicador').value];
 const cor=['#12496c','#cb5900','#087767','#8a42b5'];
 const X=k=>65+(k-ini)*742/Math.max(1,n);
 function plot(id,indices,H){
  const principal=id==='precoGraf', marcar=principal&&$('linhas').checked;
  const linhas=marcar?a.linhas:[];
  const limites=marcar?[[a.alvo,alvoForm(a)?'Alvo':'Máx.','#007566'],[a.stop,'Stop','#b02a32']].filter(x=>x[0]!=null):
    indices[0]===7?[[70,'70','#ae4312'],[30,'30','#047065']]:indices[0]===8?[[80,'80','#ae4312'],[20,'20','#047065']]:[5,10,12,13].includes(indices[0])?[[0,'0','#657787']]:[];
  const vals=[...indices.flatMap(i=>g[i].slice(ini)),...linhas.flat().map(z=>z[1]),...limites.map(z=>z[0])].filter(Number.isFinite);
  const lo=Math.min(...vals,Infinity),hi=Math.max(...vals,-Infinity);
  if(!vals.length){$(id).innerHTML='Sem histórico suficiente';return}
  const Y=v=>H-34-(v-lo)/(hi-lo||1)*(H-63);
  let svg=`<svg viewBox="0 0 960 ${H}" style="width:100%;min-width:620px" role="img" aria-label="${nomes[indices[0]]}"><defs><clipPath id="clip${id}"><rect x="65" width="743" height="${H}"/></clipPath></defs>`;
  for(let i=0;i<=4;i++){
   const v=lo+(hi-lo)*i/4;
   svg+=`<path stroke="#dae3e8" d="M65 ${Y(v)}H807"/><text text-anchor="end" x="62" y="${Y(v)+4}">${num(v)}</text><text x="${X(ini+Math.round(i*n/4))}" y="${H-8}" text-anchor="middle">${g[0][ini+Math.round(i*n/4)]}</text>`;
   if(hi===lo)break
  }
  indices.forEach((j,k)=>{
   const pts=g[j].slice(ini).map((v,i)=>v==null?'':(j===10?'M'+X(ini+i)+' '+Y(0)+'L':i===0||g[j][ini+i-1]==null?'M':'L')+X(ini+i)+' '+Y(v)).join(' ');
   svg+=`<path fill="none" stroke="${cor[k]}" stroke-width="${k===0?2:1.6}" d="${pts}"/>`
  });
  for(const line of linhas){
   const pts=line.map(([i,v])=>X(fim+i)+','+Y(v)).join(' ');
   svg+=`<polyline clip-path="url(#clip${id})" points="${pts}" fill="none" stroke="#ac158b" stroke-width="3" stroke-dasharray="7 3"/>`
  }
  let ultimo=-40;
  for(const [v,l,c] of limites.sort((a,b)=>b[0]-a[0])){
   ultimo=Math.max(ultimo+17,Y(v)+4);
   svg+=`<path stroke="${c}" stroke-width="1.6" stroke-dasharray="5 4" d="M65 ${Y(v)}H807"/><text x="815" y="${ultimo}" fill="${c}">${principal?l+' '+num(v)+' '+a.moeda:l}</text>`
  }
  $(id).innerHTML='<p>'+indices.map((j,k)=>'<b style="color:'+cor[k]+'">━ '+nomes[j]+'</b>').join('　')+'</p><div class=w>'+svg+'<path class=cursor stroke="#608195" stroke-dasharray="3 3" d="M807 20V'+(H-30)+'"/></svg></div>';
  const el=$(id).querySelector('svg');
  if(principal){
   el.onclick=()=>ficha(a);
   if(el.setAttribute){
    el.setAttribute('role','button');el.setAttribute('tabindex','0');
    el.setAttribute('aria-label','Evolução do preço · abrir empresa e notícias');
   }
  }
  el.onpointermove=el.onpointerdown=ev=>{
   const r=el.getBoundingClientRect();ler(ini+Math.round(Math.min(1,Math.max(0,((ev.clientX-r.left)*960/r.width-65)/742))*n))
  };
 }
 function ler(i){
  $('leitura').textContent=g[0][i]+'  ·  '+[...preco,...ind].map(j=>nomes[j]+' '+num(g[j][i])).join('  ·  ');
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
 if(watch.has(a.t))localStorage.setItem(cacheExt+a.t,JSON.stringify({...a,graf:null}));
 else localStorage.removeItem(cacheExt+a.t)
 }catch{avisoLocal()}
}
for(const t of watch){
 if(D.acoes.some(a=>a.t===t))continue;
 try{
  const salvo=JSON.parse(localStorage.getItem(cacheExt+t)||'null');
  if(salvo?.externa&&salvo.t===t&&Array.isArray(salvo.historicoExt))D.acoes.push(salvo)
 }catch{}
}
let sequencia=0;
async function consultarYahoo(tipo,q){
 const ctrl=new AbortController(),tempo=setTimeout(()=>ctrl.abort(),45000);
 try{
 const r=await fetch('http://127.0.0.1:8765/'+tipo+'?q='+encodeURIComponent(q),{headers:{'X-Pesquisa':'1'},signal:ctrl.signal,credentials:'omit',redirect:'error'});
 if(!r.ok)throw Error();
 return await r.json()
 }catch{return {erro:'Serviço local indisponível. Consulta «Ajuda» e verifica a permissão de acesso à rede local.'}}
 finally{clearTimeout(tempo)}
}
async function procurarFora(t){
 const q=$('q').value.trim(),id=++sequencia,box=$('resultadosYahoo');
 if(!t&&q&&D.acoes.some(a=>!a.externa&&(a.t===termoBusca(q)||normalizarBusca(a.nome)===normalizarBusca(q)))){
  box.textContent='';render();$('tit').scrollIntoView();return
 }
 if(!q&&!t){box.textContent='Escreve primeiro um nome ou símbolo.';return}
 if(D.demo){box.textContent='A demonstração só contém dados fictícios. A consulta externa funciona na versão publicada com o serviço local.';return}
 box.textContent=t?'A analisar '+t+'…':'A consultar o Yahoo Finance…';
 const dados=await consultarYahoo(t?'acao':'procurar',t||q);
 if(id!==sequencia)return;
 box.textContent='';
 if(dados.erro){
  box.textContent=dados.erro;
  const candidato=termoBusca(q);
  if(!t&&/^[A-Z0-9][A-Z0-9.-]{0,24}$/.test(candidato)&&!dados.erro.startsWith('Serviço local')){
    const b=document.createElement('button');b.textContent='Tentar diretamente '+candidato;b.onclick=()=>procurarFora(candidato);box.appendChild(b)
  }
  return
 }
 if(t){
  if(dados.t!==t||!dados.externa||!Array.isArray(dados.historicoExt)){box.textContent='Dados inválidos.';return}
  dados.apoio=fracaoCompra(dados.votos);
  const i=D.acoes.findIndex(a=>a.t===t);
  if(i<0)D.acoes.push(dados);else if(D.acoes[i].externa)D.acoes[i]=dados;
  salvarExterna(dados);atualizarAvisos(t);contador();
  $('q').value=t;render();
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
     $('q').value=simbolo;box.textContent='';render();$('tit').scrollIntoView()
    }else procurarFora(simbolo)
  };
  box.appendChild(b)
 };
 for(const a of dados)adicionar(a.t,a.nome,a.bolsa);
 const simbolo=termoBusca(q);
 if(/^[A-Z0-9][A-Z0-9.-]{0,24}$/.test(simbolo))adicionar(simbolo,'Consultar símbolo diretamente','');
 if(!vistos.size)box.textContent='Nenhuma ação encontrada. Tenta o símbolo da bolsa.'
}
$('ajudaTopo').onclick=()=>$('guiaTopo').showModal();
$('fecharBusca').onclick=()=>{sequencia++;$('resultadosYahoo').textContent='';$('q').focus()};
$('buscarYahoo').onclick=()=>procurarFora();
$('q').onkeydown=ev=>{if(ev.key==='Escape')$('fecharBusca').onclick();if(ev.key==='Enter'&&$('q').value.trim()){$('resultadosYahoo').textContent='';$('tit').scrollIntoView()}};
$('q').oninput=()=>{
 sequencia++;
 const box=$('resultadosYahoo');
 box.textContent='';render();
 if(!$('q').value.trim())return;
 if(!linhasCSV.length){box.textContent='Sem resultados no dashboard. Usa o botão Yahoo Finance para pesquisar outras ações.';return}
 for(const a of linhasCSV.slice(0,5)){
  const b=document.createElement('button');
  b.textContent=a.t+' · '+a.nome;
  b.onclick=()=>{sequencia++;box.textContent='';$('q').value=a.t;render();$('tit').scrollIntoView()};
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
function sinalizar(){
 const n=caixa.pendentes.length;
 $('novoAlerta').hidden=!n;
 $('sino').title=n?'Alterações por ler · '+n:'Sem alterações por ler';
 $('sino').setAttribute?.('aria-label','Watch List · '+$('sino').title)
}
function guardarAvisos(){
 try{localStorage.setItem(chaveAvisos,JSON.stringify(caixa))}catch{avisoLocal()}
 sinalizar()
}
function atualizarAvisos(ticker=null){
 const anteriores=new Map(D.rankingAnterior.map(a=>[a.t,a]));
 for(const t of Object.keys(caixa.base))if(!watch.has(t))delete caixa.base[t];
 caixa.pendentes=caixa.pendentes.filter(n=>watch.has(n.t));
 for(const a of D.acoes){
  if(!watch.has(a.t)||(ticker&&ticker!==a.t)||!a.serie||!a.data||!ordem.slice(0,4).includes(a.decisao))continue;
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
 painel.textContent=caixa.pendentes.length?'':'Não há alterações de decisão por ler.';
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
$('sino').onclick=abrirAvisos;
$('avisosWatch').onclose=()=>{$('listaAvisos').textContent=''};
atualizarAvisos();
contador();
modo=D.pedido||'todos';filtrar();</script>"""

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
            dec=b["tecnica"]
            if dec=="Compra forte" and not ((a.get("media") or 9)<=2 and (a.get("n") or 0)>=10):
                dec="Compra"
            pot=round(100*(b["alvo"]/b["preco"]-1),2) if b["alvo"] and b["preco"] else None
            registos.append(dict(t=a["t"],setor=a["setor"],data=b["data"],decisao=dec,
                                 pontos=b["pontos"],tendencia=b["tendencia"],formacao=b["formacao"],sinais=[v[2] for v in b["ind"]],prazo=b["prazo"],votos=a.get("votos"),rrReal=b.get("rrReal"),ajustado=round(pot/b["atrPct"],2) if pot is not None and b.get("atrPct") else None,potencial=pot))
        return hoje,anterior,registos
    try:
        if os.getenv("GITHUB_ACTIONS")=="true":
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
    d=empresa.history(period="2y",interval="1d",auto_adjust=True,timeout=12,raise_errors=True)
    d=d[["Close","High","Low","Volume"]].replace([np.inf,-np.inf],np.nan).dropna().sort_index()
    d=d[~d.index.duplicated(keep="last")]
    if d.empty or d.Close.iloc[-1]<=0: raise ValueError("Sem cotações válidas")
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
    if len(d)>=MIN_SESSOES:
        a.update(analisar(d))
        a["decisao"]=a["tecnica"]
        if a["decisao"]=="Compra forte" and not ((a["media"] or 9)<=2 and (a["n"] or 0)>=10):
            a["decisao"]="Compra"
        if a["alvo"] and a["preco"]>0:
            a["potencial"]=round(100*(a["alvo"]/a["preco"]-1),2)
            if a.get("atrPct"): a["ajustado"]=round(a["potencial"]/a["atrPct"],2)
    elif len(d)>=41:
        parcial=analisar(d)
        a.update(graf=parcial["graf"],ind=parcial["ind"])
    if len(d)<41:
        a["graf"]=[d.index.strftime("%Y-%m-%d").tolist(),d.Close.tolist(),[None]*len(d),d.Volume.tolist()]
    if a["alvoA"] and a["preco"]>0:
        u=100*(a["alvoA"]/a["preco"]-1)
        a.update(upsideAnalistas=round(u,2),avaliacao="Subvalorizada" if u>=15 else "Sobrevalorizada" if u<=-15 else "Valor justo")
    a["historicoExt"]=a.pop("graf")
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


def main():
    partes = []
    origens = {}
    pertenças = {}
    for ind in INDICES_ATIVOS:
        if ind == "sp500":
            tabela = componentes(500); tag = 500
        elif ind == "sp400":
            tabela = componentes(400); tag = 400
        elif ind == "sp600":
            tabela = componentes(600); tag = 600
        elif ind == "ftse100":
            tabela = componentes_ftse100(); tag = "ftse100"
        elif ind == "msci":
            tabela = componentes_msci(); tag = "msci"
        else:
            continue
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
    def _fx(par, demo_val):
        if DEMO: return demo_val
        df_fx = px.get(par)
        return float(df_fx.Close.iloc[-1]) if df_fx is not None and not df_fx.empty else None
    fx_usd = {
        "USD": 1.0,
        "EUR": _fx("EURUSD=X", 1.10),
        "GBP": _fx("GBPUSD=X", 1.27),
        "GBp": (_fx("GBPUSD=X", 1.27) / 100.0) if _fx("GBPUSD=X", 1.27) else None,
        "CHF": _fx("CHFUSD=X", 1.13),
        "DKK": _fx("DKKUSD=X", 0.147),
    }
    avisos = []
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
    acoes, pendentes = [], []
    for _, x in emp.iterrows():
        d = px.get(x.Symbol)
        t_sym = x.Symbol
        moeda_ini = (
            "EUR" if t_sym.endswith((".AS", ".PA", ".DE", ".MI", ".MC")) else
            "GBP" if t_sym.endswith(".L") else
            "CHF" if t_sym.endswith(".SW") else
            "DKK" if t_sym.endswith(".CO") else
            "USD"
        )
        a = dict(t=t_sym, nome=x.Security, setor=x["GICS Sector"], lista=t_sym in LISTA,
                 indice=t_sym in indice, adicional=t_sym in ADICIONAIS, moeda=moeda_ini)
        a.update(indices=sorted(pertenças.get(x.Symbol,())),origemIndice=origens.get(x.Symbol),**medidas(d),**volume_sessao(d,t_sym))
        if d is None or len(d) < MIN_SESSOES:
            motivo = "Sem cotação" if d is None else f"Histórico curto ({len(d)}/{MIN_SESSOES})"
            if d is not None and len(d)>=41:
                parcial=analisar(d)
                a.update(graf=parcial["graf"], ind=parcial["ind"], linhas=[], stop=None)
            pendentes.append(dict(a, decisao="Sem dados", formacao=motivo,
                    preco=None if d is None else round(float(d.Close.iloc[-1]),2),
                    data=None if d is None else str(d.index[-1].date())))
            continue
        a.update(analisar(d))
        a["potencial"] = round(100*(a["alvo"]/a["preco"]-1),2) if a["alvo"] and a["preco"]>0 else None
        acoes.append(a)
    if not acoes: sys.exit("Não foi possível obter cotações. Verifique a ligação e atualize o yfinance.")
    ultima = max(a["data"] for a in acoes)
    avisar("Sessão anterior à mais recente", [f"{a['t']} ({a['data']})" for a in acoes if a["data"] < ultima])
    if enriquecer(acoes+pendentes):
        avisos.append("O fornecedor limitou as consultas financeiras. Alguns perfis ficaram incompletos.")
    for a in acoes+pendentes:
        valor=a.pop("capLocal",None)
        moeda=a.pop("capMoeda",None)
        if moeda: a["moeda"]=moeda
        taxa=positivo(fx_usd.get("GBp" if moeda=="GBX" else moeda))
        if valor and not taxa: a["fonteCap"]="Câmbio indisponível para "+str(moeda)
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
    print("Capitalização em USD:",sum(bool(a["capUSD"]) for a in acoes+pendentes),"de",len(acoes+pendentes))
    avisar("Sem consenso disponível entre as ações consultadas",
           [a["t"] for a in acoes if a["pontos"] >= 3 and a.get("media") is None])
    _,sp,_ = comparar_ytd(px.get("SPY"),px.get("SPY"))
    setores = []
    for nome, etf in ETF.items():
        grupo = [a for a in acoes if a["setor"]==nome]
        y,referencia,corte=comparar_ytd(px.get(etf),px.get("SPY"))
        for a in grupo:
            a["supera"] = a["ytd"] > y if y is not None and a["ytd"] is not None else None
            a["decisao"] = a["tecnica"]
            # compra forte exige também consenso dos analistas
            if a["tecnica"]=="Compra forte" and not ((a.get("media") or 9)<=2.0 and (a.get("n") or 0)>=10): a["decisao"]="Compra"
        setores.append(dict(nome=nome, ytd=y, etf=etf, referencia=referencia, corte=corte, rel=None if y is None else round(y-referencia,2),
            batem=sum(a["supera"] is True for a in grupo) if y is not None else None, fortes=sum(a["decisao"]=="Compra forte" for a in grupo), compras=sum(a["decisao"]=="Compra" for a in grupo)))
    setores.sort(key=lambda s: -(s["ytd"] if s["ytd"] is not None else -999))
    mes = dt.datetime.now(dt.timezone.utc).month
    nomes_meses = "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()
    dados = dict(recolha=int(time.time()),ampliado=AMPLIAR,meses=[nomes_meses[mes-2],nomes_meses[mes-1]],demo=DEMO, data=ultima, total=len(ticks), analisadas=len(acoes),
                 gerado=dt.datetime.now(dt.timezone.utc).strftime("%d/%m/%Y %H:%M UTC"), sp=sp, setores=setores, acoes=acoes+pendentes)
    out = pathlib.Path(__file__).with_name("dashboard.html")
    sessao,dataAnterior,rankingAnterior=comparar_sessoes(out,px,acoes)
    def serializar(obj):
        return json.dumps(obj, default=float, separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    calendarios, blocos = {}, []
    for a in sorted(dados["acoes"],key=lambda x:(not x["lista"],-x.get("pontos",-99))):
        if "graf" not in a: continue
        datas,*valores=a["graf"]
        cal=calendarios.setdefault(tuple(datas),len(calendarios))
        a["graf"]=len(blocos)+1
        blocos.append(f'<script type="application/json" id="graf-{a["graf"]}">'+serializar([cal,*valores])+'</script>')
    dados["calendarios"]=list(calendarios)
    resumo={k:v for k,v in dados.items() if k not in ("calendarios","acoes")}
    pagina=HTML.replace("__RESUMO__",serializar(resumo)).replace("__DADOS__",serializar(dict(acoes=dados["acoes"],calendarios=dados["calendarios"],sessao=sessao,dataAnterior=dataAnterior,rankingAnterior=rankingAnterior)))
    out.write_text(pagina+"".join(blocos),encoding="utf-8")
    print("Criado:", out, "|", len(acoes), "ações"); 
    if not DEMO and not os.getenv("CI"): webbrowser.open(out.resolve().as_uri())

if __name__ == "__main__":
    if "--pesquisa" in sys.argv:
        if DEMO: sys.exit("Usa --pesquisa sem --demo.")
        pesquisa_local()
    else:
        main()
