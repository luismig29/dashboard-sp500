"""Dashboard técnico do S&P 500. Uso: python dashboard_sp500.py  (--demo = dados fictícios)"""
import sys, io, json, datetime as dt, webbrowser, pathlib, urllib.request
import os, time, tempfile
MIN_SESSOES = 210
import numpy as np, pandas as pd
DEMO = "--demo" in sys.argv
ETF = {"Energy":"XLE","Materials":"XLB","Industrials":"XLI","Consumer Discretionary":"XLY","Consumer Staples":"XLP","Health Care":"XLV","Financials":"XLF","Information Technology":"XLK","Communication Services":"XLC","Utilities":"XLU","Real Estate":"XLRE"}

def empresas():
    if DEMO:
        return pd.DataFrame([(f"D{i:03d}", f"Empresa fictícia {i}", list(ETF)[i % 11]) for i in range(220)], columns=["Symbol","Security","GICS Sector"])
    req = urllib.request.Request("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", headers={"User-Agent":"Mozilla/5.0"})
    t = pd.read_html(io.StringIO(urllib.request.urlopen(req, timeout=30).read().decode()))[0]
    t["Symbol"] = t["Symbol"].str.replace(".", "-", regex=False)
    return t[["Symbol","Security","GICS Sector"]]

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

def analisar(df):
    c, h, l, v = df.Close, df.High, df.Low, df.Volume
    p = c.iloc[-1]; m50 = c.rolling(50).mean().iloc[-1]; m200 = c.rolling(200).mean().iloc[-1]
    e20 = c.ewm(span=20, adjust=False).mean().iloc[-1]
    osc = (c.rolling(3).mean()-c.rolling(13).mean()).iloc[-1]
    macd = c.ewm(alpha=.15, adjust=False).mean()-c.ewm(alpha=.075, adjust=False).mean()
    sinal = macd.ewm(alpha=.2, adjust=False).mean()
    mom = p-c.iloc[-11]; d = c.diff()
    rsi = 100-100/(1+d.clip(lower=0).rolling(14).mean()/(-d.clip(upper=0)).rolling(14).mean())
    lo, hi = l.rolling(9).min(), h.rolling(9).max()
    K = 100*(c-lo).rolling(3).sum()/(hi-lo).rolling(3).sum(); D = K.rolling(3).mean()
    obv = (np.sign(d).fillna(0)*v).cumsum()
    r, k = rsi.iloc[-1], K.iloc[-1]
    ind = [("Média exponencial 20", f"{e20:.2f}", 1 if p>e20 else -1),
      ("Oscilador 3−13", f"{osc:.2f}", 1 if osc>0 else -1),
      ("MACD vs sinal", f"{macd.iloc[-1]:.2f} / {sinal.iloc[-1]:.2f}", 1 if macd.iloc[-1]>sinal.iloc[-1] else -1),
      ("Momento 10", f"{mom:.2f}", 1 if mom>0 else -1),
      ("RSI 14", f"{r:.0f}", -1 if r>70 or r<45 else (1 if r>50 else 0)),
      ("Estocástico K / %D", f"{k:.0f} / {D.iloc[-1]:.0f}", 0 if k>80 else (1 if k>D.iloc[-1] else -1)),
      ("OBV (20 dias)", "a subir" if obv.iloc[-1]>obv.iloc[-21] else "a descer", 1 if obv.iloc[-1]>obv.iloc[-21] else -1)]
    tend = "Alta" if p>m50>m200 else "Baixa" if p<m50<m200 else "Lateral"
    nome, s, alvo = formacao(c.values, h.values, l.values)
    pontos = sum(x[2] for x in ind) + {"Alta":2,"Lateral":0,"Baixa":-2}[tend] + 2*s
    dec = "Compra forte" if pontos>=7 else "Compra" if pontos>=3 else "Manter" if pontos>=-2 else "Venda"
    if alvo is None or (s>0 and alvo<=p):
        alvo = h.iloc[-252:].max(); origem = "máximo de 52 semanas"
        if alvo <= p*1.02: alvo, origem = None, "sem alvo (em máximos)"
    else: origem = "altura da formação"
    stop = l.iloc[-20:].min()*.99
    rr = (alvo-p)/(p-stop) if alvo and alvo>p>stop else None
    ano = c[c.index.year < c.index[-1].year]
    f = lambda x: None if x is None or pd.isna(x) else round(float(x),2)
    return dict(preco=f(p), tendencia=tend, formacao=nome, alvo=f(alvo), origem=origem, stop=f(stop), rr=f(rr),
        pontos=int(pontos), tecnica=dec, ind=ind, ytd=f((p/ano.iloc[-1]-1)*100) if len(ano) else None,
        m50=f(m50), m200=f(m200), serie=[f(x) for x in c.iloc[-120:]], data=str(c.index[-1].date()))

def analistas(a):
    if a["pontos"] < 3: return
    try:
        if DEMO: i = {"recommendationMean":1.3+(hash(a["t"])%15)/10, "numberOfAnalystOpinions":20, "targetMeanPrice":a["preco"]*1.15}
        else:
            import yfinance as yf; i = yf.Ticker(a["t"]).info
        a.update(media=i.get("recommendationMean"), n=i.get("numberOfAnalystOpinions"), alvoA=i.get("targetMeanPrice"))
    except Exception as e: print("Sem dados de analistas:", a["t"], e)

HTML = """<!doctype html><html lang=pt><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>S&P 500 técnico</title>
<style>body{font:14px system-ui;margin:0;padding:16px;background:#f4f7f8;color:#112c43}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}
.c{background:#fff;border-radius:8px;padding:12px;cursor:pointer;border:2px solid transparent}.c:hover{border-color:#00746c}table{width:100%;border-collapse:collapse;background:#fff}
td,th{padding:6px;border-bottom:1px solid #dde5e8;text-align:left}tbody tr{cursor:pointer}.w{overflow-x:auto}.p{color:#00746c}.n{color:#b44130}input{padding:8px;margin:10px 0}</style>
<h1>S&amp;P 500 · análise técnica</h1><p id=info></p><div id=estado role=status style="margin:12px 0;line-height:1.6"></div><div class=g id=sec></div><input id=q placeholder="Procurar ticker"><h2 id=tit></h2><div class=w id=tab></div><div id=det></div>
<script>const D=__DADOS__;const $=i=>document.getElementById(i),e=x=>String(x??'—').replace(/[&<>"]/g,m=>'&#'+m.charCodeAt(0)+';'),pc=x=>x==null?'—':`<span class=${x>=0?'p':'n'}>${x.toFixed(1)}%</span>`;
$('info').innerHTML=(D.demo?'<b class=n>DEMONSTRAÇÃO: dados fictícios.</b> ':'')+`Última sessão disponível: ${e(D.data)} · S&amp;P 500 no ano: ${pc(D.sp)}. Regras automáticas; não é aconselhamento financeiro.`;
const estado=$('estado');
estado.innerHTML='<b>'+D.acoes.length+' de '+D.total+' ações analisadas</b> · Gerado em '+e(D.gerado)+'<br>'+
D.avisos.map(x=>'<span class=n>'+e(x)+'</span>').join('<br>');
for(const s of D.setores){const d=document.createElement('div');d.className='c';d.innerHTML=`<b>${e(s.nome)}</b><br>Setor no ano: ${pc(s.ytd)}<br>Contra o S&amp;P: ${pc(s.rel)}<br>${s.batem==null?'Comparação indisponível':s.batem+' ações superam o setor'}<br>${s.fortes} compras fortes`;d.onclick=()=>top10(s.nome);$('sec').appendChild(d)}
function tabela(l,t){$('tit').textContent=t;$('det').innerHTML='';$('tab').innerHTML=l.length?'<table><thead><tr><th>#<th>Ação<th>Preço<th>No ano<th>Supera setor<th>Tendência<th>Formação<th>Alvo<th>G/R<th>Analistas<th>Decisão</tr></thead><tbody>'+l.map((a,i)=>`<tr data-t="${e(a.t)}"><td>${i+1}<td><b>${e(a.t)}</b> ${e(a.nome)}<td>${a.preco}<td>${pc(a.ytd)}<td>${a.supera==null?'—':a.supera?'Sim':'Não'}<td>${a.tendencia}<td>${a.formacao}<td>${e(a.alvo)}<td>${e(a.rr)}<td>${a.media?a.media.toFixed(2)+' ('+e(a.n)+')':'—'}<td><b>${a.decisao}</b>`).join('')+'</tbody></table>':'Nenhuma ação cumpre os critérios hoje.';
for(const r of document.querySelectorAll('tbody tr'))r.onclick=()=>detalhe(r.dataset.t)}
function top10(s){const l=D.acoes.filter(a=>a.setor==s&&a.decisao=='Compra forte').sort((a,b)=>b.pontos-a.pontos||a.media-b.media||(b.rr||0)-(a.rr||0)).slice(0,10);tabela(l,`${s}: compras fortes (${l.length} de 10)`)}
function detalhe(t){const a=D.acoes.find(x=>x.t==t),v=a.serie,mn=Math.min(...v),mx=Math.max(...v),pts=v.map((y,i)=>`${i*5},${150-(y-mn)/(mx-mn||1)*140}`).join(' ');
$('det').innerHTML=`<h2>${e(a.t)} · ${a.decisao} (${a.pontos} pontos)</h2><svg viewBox="0 0 600 160" style="width:100%;background:#fff"><polyline fill=none stroke="#112c43" stroke-width=2 points="${pts}"/></svg><p>Sessão de ${e(a.data)} · Tendência ${a.tendencia} (média 50: ${e(a.m50)}; média 200: ${e(a.m200)}). ${a.formacao}. Alvo ${e(a.alvo)} (${a.origem}); stop ${a.stop}; ganho/risco ${e(a.rr)}. Alvo médio dos analistas: ${e(a.alvoA&&a.alvoA.toFixed(2))}. <a target=_blank href="https://finance.yahoo.com/quote/${e(a.t)}/analysis">Ver analistas</a></p><table>`+a.ind.map(i=>`<tr><td>${i[0]}<td>${i[1]}<td class=${i[2]<0?'n':'p'}>${i[2]>0?'Favorável':i[2]<0?'Desfavorável':'Neutro'}`).join('')+'</table>';$('det').scrollIntoView()}
$('q').oninput=ev=>{const v=ev.target.value.toUpperCase();v&&tabela(D.acoes.filter(a=>a.t.startsWith(v)).slice(0,30),'Pesquisa')};</script>"""

def main():
    emp = empresas(); ticks = list(emp.Symbol); px = cotacoes(ticks+list(ETF.values())+["SPY"])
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
    acoes = []
    for _, x in emp.iterrows():
        d = px.get(x.Symbol)
        if d is None or len(d) < MIN_SESSOES: continue
        acoes.append(dict(t=x.Symbol, nome=x.Security, setor=x["GICS Sector"], **analisar(d)))
    if not acoes: sys.exit("Não foi possível obter cotações. Verifique a ligação e atualize o yfinance.")
    ultima = max(a["data"] for a in acoes)
    avisar("Sessão anterior à mais recente", [f"{a['t']} ({a['data']})" for a in acoes if a["data"] < ultima])
    for a in acoes:
        analistas(a)
    avisar("Sem consenso disponível entre as ações consultadas",
           [a["t"] for a in acoes if a["pontos"] >= 3 and a.get("media") is None])
    def ytd(t):
        return analisar(px[t])["ytd"] if t in px and len(px[t])>=MIN_SESSOES else None
    sp = ytd("SPY"); setores = []
    for nome, etf in ETF.items():
        grupo = [a for a in acoes if a["setor"]==nome]; y = ytd(etf)
        for a in grupo:
            a["supera"] = a["ytd"] > y if y is not None and a["ytd"] is not None else None
            a["decisao"] = a["tecnica"]
            # compra forte exige também consenso dos analistas
            if a["tecnica"]=="Compra forte" and not ((a.get("media") or 9)<=2.0 and (a.get("n") or 0)>=10): a["decisao"]="Compra"
        setores.append(dict(nome=nome, ytd=y, rel=None if y is None or sp is None else y-sp,
            batem=sum(a["supera"] is True for a in grupo) if y is not None else None, fortes=sum(a["decisao"]=="Compra forte" for a in grupo)))
    setores.sort(key=lambda s: -(s["ytd"] or -999))
    dados = dict(demo=DEMO, data=ultima, avisos=avisos, total=len(ticks),
                 gerado=dt.datetime.now(dt.timezone.utc).strftime("%d/%m/%Y %H:%M UTC"), sp=sp, setores=setores, acoes=acoes)
    out = pathlib.Path(__file__).with_name("dashboard.html")
    out.write_text(HTML.replace("__DADOS__", json.dumps(dados, default=float).replace("<","\\u003c").replace("NaN","null")), encoding="utf-8")
    print("Criado:", out, "|", len(acoes), "ações"); 
    if not DEMO and not os.getenv("CI"): webbrowser.open(out.resolve().as_uri())

if __name__ == "__main__":
    main()