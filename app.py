import streamlit as st
import numpy as np
import plotly.graph_objects as go
from estatistica import (tamanho_amostra, simular_espiada, demo_cuped,
                         detectar_srm, analisar_proporcoes)

st.set_page_config(page_title="Laboratório de Experimentação", page_icon="🧪", layout="wide")

# ---------------- CSS premium ----------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@600;700;800&family=Inter:wght@400;500;600&display=swap');
.stApp {background: radial-gradient(1100px 520px at 12% -8%, #1a2342 0%, #0a0f1e 50%, #060912 100%); color:#e8ecf6;}
#MainMenu, footer, header {visibility:hidden;}
.block-container {padding-top:1.8rem; max-width:1120px;}
h1,h2,h3 {font-family:'Sora',sans-serif !important; letter-spacing:-.02em;}
.stApp, p, span, label, div {font-family:'Inter',sans-serif;}
.hero {font-family:'Sora'; font-weight:800; font-size:2.3rem; line-height:1.1;
  background:linear-gradient(92deg,#fff 0%,#9db4ff 55%,#7c6cff 100%);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;}
.sub {color:#97a3c2; max-width:760px; margin-bottom:.3rem;}
.pill {display:inline-block; padding:4px 12px; border-radius:999px; font-size:.78rem; font-weight:600;
  color:#bcd0ff; background:rgba(124,108,255,.12); border:1px solid rgba(124,108,255,.35); margin-bottom:1rem;}
.card {background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.08); border-radius:16px;
  padding:20px 22px; backdrop-filter:blur(8px);}
.card-label {color:#8b97b8; font-size:.76rem; font-weight:600; text-transform:uppercase; letter-spacing:.05em;}
.card-value {font-family:'Sora'; font-weight:700; font-size:2rem; margin-top:4px;}
.bad {color:#f87171;} .good {color:#34d399;} .accent {color:#7c6cff;}
.veredito {border-radius:14px; padding:16px 20px; font-weight:600; margin-top:10px;}
.v-bad {background:rgba(248,113,113,.12); border:1px solid rgba(248,113,113,.4); color:#fca5a5;}
.v-good {background:rgba(52,211,153,.12); border:1px solid rgba(52,211,153,.4); color:#6ee7b7;}
</style>
""", unsafe_allow_html=True)

PURPLE, CYAN, GREEN, RED, GRAY = "#7c6cff", "#22d3ee", "#34d399", "#f87171", "rgba(255,255,255,.2)"
def layout(fig, h=380):
    fig.update_layout(template="plotly_dark", height=h, paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter", color="#cdd6ee"),
        margin=dict(t=30, b=10, l=10, r=10),
        xaxis=dict(gridcolor="rgba(255,255,255,.05)", zeroline=False),
        yaxis=dict(gridcolor="rgba(255,255,255,.06)", zeroline=False),
        legend=dict(orientation="h", y=1.12, x=0, bgcolor="rgba(0,0,0,0)"))
    return fig

st.markdown('<div class="pill">Experimentação · Rigor Estatístico</div>', unsafe_allow_html=True)
st.markdown('<div class="hero">Laboratório de Testes A/B</div>', unsafe_allow_html=True)
st.markdown('<div class="sub">A maioria dos testes A/B é lida errada, e isso custa dinheiro. '
            'Aqui você vê, ao vivo, os erros que invalidam experimentos e as técnicas que '
            'os profissionais usam pra acertar.</div>', unsafe_allow_html=True)
st.write("")

t1, t2, t3, t4, t5 = st.tabs(["🎯 O teste ingênuo mente", "📐 Tamanho de amostra",
                              "⚡ CUPED", "🚨 Detector de SRM", "✅ Analisar meu teste"])

# ===== TAB 1: PEEKING =====
with t1:
    st.subheader("Espiar o resultado infla o falso positivo")
    st.caption("Simulamos centenas de testes onde A e B são IDÊNTICOS (não há efeito real). "
               "Quem espia o resultado e para quando 'deu significativo' declara vitórias que não existem.")
    c = st.columns(2)
    n_peeks = c[0].slider("Quantas vezes você espia o resultado", 1, 20, 10)
    n_sims = c[1].slider("Número de experimentos simulados", 200, 1000, 500, 100)

    @st.cache_data(show_spinner=False)
    def roda(n_peeks, n_sims):
        return simular_espiada(n_peeks, 150, n_sims)
    with st.spinner("Simulando experimentos..."):
        r = roda(n_peeks, n_sims)

    a, b = st.columns(2)
    a.markdown(f'<div class="card"><div class="card-label">Falso positivo correto (testa 1x no fim)</div>'
               f'<div class="card-value good">{r["taxa_correta"]*100:.0f}%</div></div>', unsafe_allow_html=True)
    b.markdown(f'<div class="card"><div class="card-label">Falso positivo espiando {n_peeks}x</div>'
               f'<div class="card-value bad">{r["taxa_espiando"]*100:.0f}%</div></div>', unsafe_allow_html=True)

    fig = go.Figure()
    fig.add_scatter(y=r["curva"]*100, x=list(range(1, n_peeks+1)), mode="lines+markers",
                    line=dict(color=RED, width=3), name="Espiando (acumulado)")
    fig.add_hline(y=5, line_dash="dot", line_color=GREEN, annotation_text="5% (o que deveria ser)")
    fig.update_layout(xaxis_title="Número de espiadas", yaxis_title="Falso positivo (%)")
    st.plotly_chart(layout(fig), use_container_width=True)
    st.markdown('<div class="veredito v-bad">Sem efeito nenhum, espiar muitas vezes faz você '
                '"descobrir" vitórias falsas. Por isso experimentos sérios definem o tamanho da '
                'amostra antes e não param no meio (ou usam testes sequenciais válidos).</div>',
                unsafe_allow_html=True)

# ===== TAB 2: SAMPLE SIZE =====
with t2:
    st.subheader("Quantas pessoas eu preciso?")
    c = st.columns(3)
    p_base = c[0].slider("Conversão atual (%)", 1.0, 50.0, 5.0, 0.5) / 100
    mde = c[1].slider("Efeito mínimo que quero detectar (%)", 1, 50, 10) / 100
    poder = c[2].slider("Poder estatístico (%)", 70, 95, 80, 5) / 100

    n = tamanho_amostra(p_base, mde, poder=poder)
    st.markdown(f'<div class="card"><div class="card-label">Amostra necessária por grupo</div>'
                f'<div class="card-value accent">{n:,}</div></div>'.replace(",", "."), unsafe_allow_html=True)

    eixo = np.linspace(0.03, 0.5, 50)
    ns = [tamanho_amostra(p_base, m, poder=poder) for m in eixo]
    fig = go.Figure(go.Scatter(x=eixo*100, y=ns, mode="lines", line=dict(color=PURPLE, width=3)))
    fig.add_vline(x=mde*100, line_dash="dash", line_color=CYAN,
                  annotation_text=f"seu alvo: {mde*100:.0f}%")
    fig.update_layout(xaxis_title="Efeito a detectar (%)", yaxis_title="Amostra por grupo",
                      yaxis_type="log")
    st.plotly_chart(layout(fig), use_container_width=True)
    st.caption("Quanto menor o efeito que você quer enxergar, mais gente precisa. "
               "Definir isso ANTES do teste é o que separa experimento de chute.")

# ===== TAB 3: CUPED =====
with t3:
    st.subheader("CUPED: detecte o mesmo efeito com metade da amostra")
    st.caption("Se você tem uma informação do cliente de ANTES do teste (ex: gasto no mês passado) "
               "correlacionada com a métrica, o CUPED usa ela pra reduzir o ruído.")
    rho = st.slider("Correlação entre a métrica e a info pré-experimento", 0.0, 0.95, 0.6, 0.05)
    d = demo_cuped(rho)

    a, b = st.columns(2)
    a.markdown(f'<div class="card"><div class="card-label">Redução de variância</div>'
               f'<div class="card-value accent">{d["reducao"]*100:.0f}%</div></div>', unsafe_allow_html=True)
    b.markdown(f'<div class="card"><div class="card-label">Amostra necessária</div>'
               f'<div class="card-value good">-{d["reducao"]*100:.0f}%</div></div>', unsafe_allow_html=True)

    fig = go.Figure()
    fig.add_histogram(x=d["y"], name="Sem CUPED", marker_color=GRAY, opacity=.7, nbinsx=60)
    fig.add_histogram(x=d["y_cuped"], name="Com CUPED", marker_color=PURPLE, opacity=.8, nbinsx=60)
    fig.update_layout(barmode="overlay", xaxis_title="Métrica", yaxis_title="Frequência")
    st.plotly_chart(layout(fig), use_container_width=True)
    st.markdown('<div class="veredito v-good">A distribuição roxa é mais estreita: menos ruído. '
                'Menos ruído significa que você precisa de menos gente pra ter certeza. '
                'É variância que vira velocidade e economia.</div>', unsafe_allow_html=True)

# ===== TAB 4: SRM =====
with t4:
    st.subheader("Detector de Sample Ratio Mismatch")
    st.caption("Você dividiu 50/50, mas chegaram números diferentes? Pode ser acaso, ou pode ser "
               "um bug que INVALIDA o teste inteiro. Este teste qui-quadrado avisa.")
    c = st.columns(2)
    n_a = c[0].number_input("Usuários no grupo A", 100, 10_000_000, 50000, step=100)
    n_b = c[1].number_input("Usuários no grupo B", 100, 10_000_000, 50620, step=100)
    s = detectar_srm(n_a, n_b)

    fig = go.Figure(go.Bar(x=["Grupo A", "Grupo B"], y=[n_a, n_b],
                           marker_color=[PURPLE, CYAN]))
    fig.add_hline(y=(n_a+n_b)/2, line_dash="dot", line_color=GRAY, annotation_text="esperado (50%)")
    st.plotly_chart(layout(fig, 300), use_container_width=True)

    if s["srm"]:
        st.markdown(f'<div class="veredito v-bad">🚨 SRM DETECTADO (p = {s["p"]:.5f}). '
                    'A diferença entre os grupos é grande demais pra ser acaso. Algo na '
                    'randomização está quebrado. NÃO confie nos resultados deste teste até resolver.</div>',
                    unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="veredito v-good">✅ Sem SRM (p = {s["p"]:.3f}). '
                    'A divisão entre os grupos é consistente com o acaso. A randomização parece sã.</div>',
                    unsafe_allow_html=True)

# ===== TAB 5: ANALYZER =====
with t5:
    st.subheader("Analisar meu teste de conversão")
    a, b = st.columns(2)
    with a:
        st.markdown("**Grupo A (controle)**")
        n_a = st.number_input("Usuários A", 1, 10_000_000, 10000, key="na")
        c_a = st.number_input("Conversões A", 0, 10_000_000, 500, key="ca")
    with b:
        st.markdown("**Grupo B (variação)**")
        n_b = st.number_input("Usuários B", 1, 10_000_000, 10000, key="nb")
        c_b = st.number_input("Conversões B", 0, 10_000_000, 560, key="cb")

    res = analisar_proporcoes(c_a, n_a, c_b, n_b)
    k1, k2, k3 = st.columns(3)
    k1.markdown(f'<div class="card"><div class="card-label">Conversão A vs B</div>'
                f'<div class="card-value">{res["p_a"]*100:.2f}% → {res["p_b"]*100:.2f}%</div></div>',
                unsafe_allow_html=True)
    k2.markdown(f'<div class="card"><div class="card-label">Lift relativo</div>'
                f'<div class="card-value accent">{res["lift"]*100:+.1f}%</div></div>', unsafe_allow_html=True)
    k3.markdown(f'<div class="card"><div class="card-label">Valor-p</div>'
                f'<div class="card-value">{res["pval"]:.4f}</div></div>', unsafe_allow_html=True)

    if res["sig"]:
        st.markdown(f'<div class="veredito v-good">✅ Diferença estatisticamente significativa. '
                    f'O intervalo de confiança do efeito vai de {res["ic"][0]*100:+.2f}pp a '
                    f'{res["ic"][1]*100:+.2f}pp. Considere também SRM e se a amostra foi definida antes.</div>',
                    unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="veredito v-bad">⚠️ Sem significância estatística (p ≥ 0.05). '
                    f'O intervalo inclui zero ({res["ic"][0]*100:+.2f}pp a {res["ic"][1]*100:+.2f}pp): '
                    'não dá pra afirmar que B é melhor. Pode faltar amostra.</div>', unsafe_allow_html=True)