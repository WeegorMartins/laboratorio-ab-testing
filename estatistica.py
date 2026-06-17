import numpy as np
from scipy import stats

def tamanho_amostra(p_base, mde_relativo, alpha=0.05, poder=0.8):
    """Quantas pessoas por grupo pra detectar um efeito, em taxa de conversão."""
    p1 = p_base
    p2 = p_base * (1 + mde_relativo)
    z_a = stats.norm.ppf(1 - alpha / 2)
    z_b = stats.norm.ppf(poder)
    num = (z_a * np.sqrt(2 * ((p1 + p2) / 2) * (1 - (p1 + p2) / 2))
           + z_b * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    den = (p2 - p1) ** 2
    return int(np.ceil(num / den))

def simular_espiada(n_peeks, n_por_peek, n_sims=500, alpha=0.05, seed=42):
    """Monte Carlo: sem NENHUM efeito real, quantas vezes 'espiar' declara vitória falsa?"""
    rng = np.random.default_rng(seed)
    primeiro_hit = np.full(n_sims, -1)
    falso_no_fim = 0
    for s in range(n_sims):
        a = np.empty(0); b = np.empty(0); hit = -1
        for k in range(n_peeks):
            a = np.concatenate([a, rng.normal(0, 1, n_por_peek)])
            b = np.concatenate([b, rng.normal(0, 1, n_por_peek)])
            _, p = stats.ttest_ind(a, b)
            if p < alpha and hit == -1:
                hit = k
        primeiro_hit[s] = hit
        _, p_fim = stats.ttest_ind(a, b)
        if p_fim < alpha:
            falso_no_fim += 1
    curva = np.array([np.mean((primeiro_hit >= 0) & (primeiro_hit <= k)) for k in range(n_peeks)])
    return {"taxa_espiando": float(np.mean(primeiro_hit >= 0)),
            "taxa_correta": falso_no_fim / n_sims, "curva": curva}

def demo_cuped(rho, n=3000, seed=1):
    """Mostra como uma variável pré-experimento reduz a variância (CUPED)."""
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n)                                  # covariável pré-experimento
    y = rho * x + np.sqrt(max(1 - rho**2, 0)) * rng.normal(0, 1, n)  # métrica correlacionada
    theta = np.cov(y, x)[0, 1] / np.var(x)
    y_cuped = y - theta * (x - x.mean())
    var_antes, var_depois = np.var(y), np.var(y_cuped)
    return {"y": y, "y_cuped": y_cuped, "var_antes": var_antes,
            "var_depois": var_depois, "reducao": 1 - var_depois / var_antes}

def detectar_srm(n_a, n_b, esperado_a=0.5):
    """Sample Ratio Mismatch: a divisão entre A e B está quebrada?"""
    total = n_a + n_b
    esp_a, esp_b = total * esperado_a, total * (1 - esperado_a)
    chi2 = (n_a - esp_a) ** 2 / esp_a + (n_b - esp_b) ** 2 / esp_b
    p = float(1 - stats.chi2.cdf(chi2, df=1))
    return {"chi2": chi2, "p": p, "srm": p < 0.001}

def analisar_proporcoes(conv_a, n_a, conv_b, n_b, alpha=0.05):
    """Análise honesta de um teste de conversão: lift, intervalo de confiança e veredito."""
    p_a, p_b = conv_a / n_a, conv_b / n_b
    lift = (p_b - p_a) / p_a if p_a > 0 else 0
    p_pool = (conv_a + conv_b) / (n_a + n_b)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
    z = (p_b - p_a) / se if se > 0 else 0
    pval = float(2 * (1 - stats.norm.cdf(abs(z))))
    se_diff = np.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    z_a = stats.norm.ppf(1 - alpha / 2)
    ic = ((p_b - p_a) - z_a * se_diff, (p_b - p_a) + z_a * se_diff)
    return {"p_a": p_a, "p_b": p_b, "lift": lift, "pval": pval, "ic": ic, "sig": pval < alpha}