import dash
from dash import dcc, html, Input, Output, dash_table
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine

# %%

# CONFIGURAÇÕES DE ESTILO (IDENTIDADE VISUAL - IESB)

COR_VERMELHA = "#A6192E"
COR_PRETA = "#111111"
COR_FUNDO = "#F8F9FA"
COR_BRANCA = "#FFFFFF"

MAPA_NOTAS = {
    "nota_media_5_notas": "Média Geral",
    "nota_cn_ciencias_da_natureza": "Ciências da Natureza",
    "nota_ch_ciencias_humanas": "Ciências Humanas",
    "nota_lc_linguagens_e_codigos": "Linguagens e Códigos",
    "nota_mt_matematica": "Matemática",
    "nota_redacao": "Redação"
}

# %%

# CONEXÃO E CARREGAMENTO DOS DADOS
def carregar_dados():
    user = 'data_iesb'
    password = 'iesb'
    host = 'bigdata.dataiesb.com'
    db = 'iesb'

    conn_string = f'postgresql://{user}:{password}@{host}/{db}'
    engine = create_engine(conn_string)

    query_enem = """
        SELECT 
            nome_uf_prova, 
            tp_lingua,
            nota_media_5_notas, 
            nota_cn_ciencias_da_natureza, 
            nota_ch_ciencias_humanas, 
            nota_lc_linguagens_e_codigos, 
            nota_mt_matematica, 
            nota_redacao 
        FROM ed_enem_2024_resultados_amos_per
    """
    df = pd.read_sql(query_enem, engine)
    
    for col in MAPA_NOTAS.keys():
        df[col] = pd.to_numeric(df[col], errors='coerce')
        
    return df

df = carregar_dados()
TOTAL_BRASIL = len(df) # Armazena o total nacional fixo
ufs_disponiveis = sorted(df["nome_uf_prova"].dropna().unique().tolist())

# %%

# APP DASH

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
server = app.server 
app.title = "Dashboard Analítico - ENEM"

# %%

# LAYOUT

app.layout = dbc.Container([
    # Cabeçalho
    dbc.Row([
        dbc.Col(
            html.Div([
                html.H1("Análise de Desempenho - ENEM 2024", className="text-center text-white pt-4 pb-2 m-0", style={"fontWeight": "bold"}),
                html.P("Painel Estatístico Avançado Integrado ao PostgreSQL - Amostra Perfeita do Enem 2024", className="text-center text-white pb-4 m-0")
            ], style={"backgroundColor": COR_VERMELHA, "borderRadius": "0 0 15px 15px", "boxShadow": "0 4px 6px rgba(0,0,0,0.1)"})
        ),
    ], className="mb-4"),
    
    dbc.Row([
        # Filtros
        dbc.Col([
            html.Div([
                html.H4("Filtros", style={"color": COR_VERMELHA, "fontWeight": "bold"}),
                html.Hr(style={"borderColor": COR_PRETA}),
                
                html.Label("Selecione as UFs:", className="fw-bold text-dark"),
                dcc.Dropdown(
                    id='filtro-uf',
                    options=[{'label': uf, 'value': uf} for uf in ufs_disponiveis],
                    value=ufs_disponiveis,
                    multi=True,
                    className="mb-4"
                ),
                
                html.Label("Filtrar por Faixa de Notas:", className="fw-bold text-dark mb-2"),
                dbc.Accordion([
                    dbc.AccordionItem([
                        html.Label(nome, className="small fw-bold"),
                        dcc.RangeSlider(
                            id=f'filtro-{col}',
                            min=0, max=1000, step=10,
                            value=[0, 1000],
                            marks={0: '0', 500: '500', 1000: '1k'},
                            tooltip={"placement": "bottom", "always_visible": False}
                        )
                    ], title=nome) for col, nome in MAPA_NOTAS.items()
                ], start_collapsed=True, flush=True),
                
            ], className="p-4 bg-white border rounded shadow-sm", style={"position": "sticky", "top": "20px"})
        ], md=3),
        
        # Cards, tabelas e gráficos
        dbc.Col([
            
            # KPI's
            html.Div(id='cards-resumo', className="mb-4"),
            
            # Frequências 
            html.H4("1. Análise Demográfica e Frequências", className="mt-2 border-bottom pb-2", style={"color": COR_VERMELHA}),
            dbc.Row([
                dbc.Col(dcc.Graph(id='grafico-uf'), md=7),
                dbc.Col(
                    html.Div([
                        html.H6("Tabela de Frequência - UF", className="text-center fw-bold mt-3"),
                        html.Div(id='tabela-freq-uf')
                    ], className="bg-white p-3 border rounded shadow-sm"), md=5
                ),
            ], className="mb-4 align-items-center"),
            
            dbc.Row([
                dbc.Col(dcc.Graph(id='grafico-lingua'), md=6),
            ]),
            
            # Distribuição de Notas 
            html.H4("2. Distribuição das Notas", className="mt-5 border-bottom pb-2", style={"color": COR_VERMELHA}),
            html.Div([
                html.Label("Selecione a nota para analisar as distribuições:", className="fw-bold me-2"),
                dcc.Dropdown(
                    id='seletor-nota-grafico',
                    options=[{'label': nome, 'value': col} for col, nome in MAPA_NOTAS.items()],
                    value='nota_mt_matematica', 
                    clearable=False,
                    style={'width': '50%'}
                ),
                dbc.Row([
                    dbc.Col(dcc.Graph(id='grafico-hist'), md=6),
                    dbc.Col(dcc.Graph(id='grafico-box'), md=6),
                ], className="mt-3")
            ], className="bg-white p-4 border rounded shadow-sm"),
            
            # Estatísticas Descritivas
            html.H4("3. Estatísticas Descritivas Detalhadas", className="mt-5 border-bottom pb-2", style={"color": COR_VERMELHA}),
            html.Div(id='tabela-estatisticas', className="bg-white p-3 border rounded shadow-sm mb-4"),
            
            # Outliers
            html.H5("Análise de Outliers", className="mt-2 border-bottom pb-2", style={"color": COR_PRETA}),
            html.Div(id='tabela-outliers', className="bg-white p-3 border rounded shadow-sm mb-5")
            
        ], md=9)
    ])
], fluid=True, style={"backgroundColor": COR_FUNDO, "minHeight": "100vh", "paddingBottom": "50px"})

# %%

# Funções e regras da aapresentação

@app.callback(
    [Output('cards-resumo', 'children'),
     Output('grafico-uf', 'figure'),
     Output('tabela-freq-uf', 'children'),
     Output('grafico-lingua', 'figure'),
     Output('grafico-hist', 'figure'),
     Output('grafico-box', 'figure'),
     Output('tabela-estatisticas', 'children'),
     Output('tabela-outliers', 'children')], 
    [Input('filtro-uf', 'value'),
     Input('seletor-nota-grafico', 'value')] + 
    [Input(f'filtro-{col}', 'value') for col in MAPA_NOTAS.keys()]
)
def atualizar_dashboard(ufs_selecionadas, nota_selecionada, *faixas_notas):
    if not ufs_selecionadas:
        ufs_selecionadas = []
        
    df_filtrado = df[df["nome_uf_prova"].isin(ufs_selecionadas)].copy()
    
    for i, col in enumerate(MAPA_NOTAS.keys()):
        faixa = faixas_notas[i]
        df_filtrado = df_filtrado[
            (df_filtrado[col] >= faixa[0]) & (df_filtrado[col] <= faixa[1]) | (df_filtrado[col].isna())
        ]
    
    # KPI's
    total_filtrado = len(df_filtrado)
    perc_brasil = (total_filtrado / TOTAL_BRASIL) * 100 if TOTAL_BRASIL > 0 else 0
    texto_uf = "Brasil Inteiro" if len(ufs_selecionadas) == len(ufs_disponiveis) else f"{len(ufs_selecionadas)} UF(s) Selecionada(s)"
    
    cards_ui = dbc.Row([
        dbc.Col(dbc.Card([dbc.CardBody([html.H6("Total Nacional (Base)", className="text-muted mb-1"), html.H3(f"{TOTAL_BRASIL:,}".replace(',', '.'), style={"color": COR_PRETA, "fontWeight": "bold"}), html.Small("Alunos em todo o Brasil", className="text-muted")])], className="shadow-sm border-0", style={"borderLeft": f"5px solid {COR_PRETA}"}), md=4),
        dbc.Col(dbc.Card([dbc.CardBody([html.H6(texto_uf, className="text-muted mb-1"), html.H3(f"{total_filtrado:,}".replace(',', '.'), style={"color": COR_VERMELHA, "fontWeight": "bold"}), html.Small("Alunos filtrados", className="text-muted")])], className="shadow-sm border-0", style={"borderLeft": f"5px solid {COR_VERMELHA}"}), md=4),
        dbc.Col(dbc.Card([dbc.CardBody([html.H6("Representatividade", className="text-muted mb-1"), html.H3(f"{perc_brasil:.1f}%", style={"color": COR_VERMELHA, "fontWeight": "bold"}), html.Small("Em relação ao Total Brasil", className="text-muted")])], className="shadow-sm border-0", style={"borderLeft": f"5px solid {COR_VERMELHA}"}), md=4),
    ])

    if df_filtrado.empty:
        fig_vazia = px.scatter(title="Nenhum dado encontrado.")
        return cards_ui, fig_vazia, html.P("Sem dados."), fig_vazia, fig_vazia, fig_vazia, html.P("Sem dados."), html.P("Sem dados.")

    # Frequencias
    freq_uf = df_filtrado["nome_uf_prova"].value_counts().reset_index()
    freq_uf.columns = ["UF", "Frequência Absoluta"]
    freq_uf["Frequência Relativa (%)"] = (freq_uf["Frequência Absoluta"] / total_filtrado * 100).round(2)
    
    fig_uf = px.bar(freq_uf, x="UF", y="Frequência Absoluta", text="Frequência Absoluta", 
                    title="Volume de Provas por UF", color_discrete_sequence=[COR_VERMELHA])
    fig_uf.update_layout(plot_bgcolor=COR_BRANCA, paper_bgcolor=COR_BRANCA, font_color=COR_PRETA)

    tabela_uf_ui = dash_table.DataTable(
        data=freq_uf.to_dict('records'),
        columns=[{"name": i, "id": i} for i in freq_uf.columns],
        page_size=8,
        style_cell={'textAlign': 'center', 'fontFamily': 'sans-serif'},
        style_header={'backgroundColor': COR_PRETA, 'color': COR_BRANCA, 'fontWeight': 'bold'},
        style_data_conditional=[{'if': {'row_index': 'odd'}, 'backgroundColor': COR_FUNDO}],
    )

    if "tp_lingua" in df_filtrado.columns and not df_filtrado["tp_lingua"].dropna().empty:
        freq_lingua = df_filtrado["tp_lingua"].value_counts().reset_index()
        freq_lingua.columns = ["Língua", "Quantidade"]
        freq_lingua['Língua'] = freq_lingua['Língua'].astype(str).replace({'0': 'Inglês', '1': 'Espanhol', '0.0': 'Inglês', '1.0': 'Espanhol'})
        fig_lingua = px.pie(freq_lingua, names="Língua", values="Quantidade", title="Proporção: Inglês vs Espanhol", hole=0.4, 
                            color_discrete_sequence=[COR_VERMELHA, COR_PRETA])
    else:
        fig_lingua = px.scatter(title="Dados de Língua Indisponíveis")

    # Histograama e Boxplot
    df_col = df_filtrado.dropna(subset=[nota_selecionada])
    nome_grafico = MAPA_NOTAS[nota_selecionada]
    
    if not df_col.empty:
        fig_hist = px.histogram(df_col, x=nota_selecionada, nbins=30, title=f"Histograma - {nome_grafico}", color_discrete_sequence=[COR_VERMELHA])
        fig_hist.update_layout(plot_bgcolor=COR_BRANCA, margin=dict(t=40, b=0, l=0, r=0))
        
        fig_box = px.box(df_col, y=nota_selecionada, title=f"Box Plot - {nome_grafico}", color_discrete_sequence=[COR_PRETA])
        fig_box.update_layout(plot_bgcolor=COR_BRANCA, margin=dict(t=40, b=0, l=0, r=0))
    else:
        fig_hist = px.scatter(title="Sem dados suficientes")
        fig_box = px.scatter(title="Sem dados suficientes")

    # Estatísticas e Outliers
    lista_stats = []
    lista_outliers = [] 
    
    for col, nome in MAPA_NOTAS.items():
        s = df_filtrado[col].dropna()
        if len(s) == 0: continue
        
        q1 = s.quantile(0.25)
        q3 = s.quantile(0.75)
        iqr = q3 - q1
        media = s.mean()
        desvio = s.std()
        
        limite_inferior = q1 - 1.5 * iqr
        limite_superior = q3 + 1.5 * iqr
        
        qtd_outliers_inf = (s < limite_inferior).sum()
        qtd_outliers_sup = (s > limite_superior).sum()
        
        lista_stats.append({
            "Variável": nome,
            "Contagem": len(s),
            "Média": round(media, 2),
            "Mediana": round(s.median(), 2),
            "Variância": round(s.var(), 2),
            "Desvio Padrão": round(desvio, 2),
            "Coef. Var (%)": round((desvio / media * 100), 2) if media > 0 else 0,
            "Mínimo": round(s.min(), 2),
            "Q1 (25%)": round(q1, 2),
            "Q3 (75%)": round(q3, 2),
            "Máximo": round(s.max(), 2)
        })
        
        if (qtd_outliers_inf > 0) or (qtd_outliers_sup > 0):
            lista_outliers.append({
                "Variável": nome,
                "Limite Inferior": round(limite_inferior, 2),
                "Qtd. Outliers Inferiores": qtd_outliers_inf,
                "Limite Superior": round(limite_superior, 2),
                "Qtd. Outliers Superiores": qtd_outliers_sup
            })
            
    #Tabelas        
    df_stats = pd.DataFrame(lista_stats)
    tabela_stats_ui = dash_table.DataTable(
        data=df_stats.to_dict('records'),
        columns=[{"name": i, "id": i} for i in df_stats.columns],
        style_cell={'textAlign': 'center', 'padding': '8px', 'fontFamily': 'sans-serif'},
        style_header={'backgroundColor': COR_VERMELHA, 'color': COR_BRANCA, 'fontWeight': 'bold', 'textAlign': 'center'},
        style_data_conditional=[
            {'if': {'row_index': 'odd'}, 'backgroundColor': COR_FUNDO}
        ],
        style_as_list_view=True,
    )
    
    if len(lista_outliers) > 0:
        df_outliers = pd.DataFrame(lista_outliers)
        tabela_outliers_ui = dash_table.DataTable(
            data=df_outliers.to_dict('records'),
            columns=[{"name": i, "id": i} for i in df_outliers.columns],
            style_cell={'textAlign': 'center', 'padding': '8px', 'fontFamily': 'sans-serif'},
            style_header={'backgroundColor': COR_PRETA, 'color': COR_BRANCA, 'fontWeight': 'bold', 'textAlign': 'center'},
            style_data_conditional=[
                {'if': {'row_index': 'odd'}, 'backgroundColor': COR_FUNDO}
            ],
            style_as_list_view=True,
        )
    else:
        tabela_outliers_ui = html.Div("Nenhum outlier detectado para a amostra selecionada.", className="alert alert-success text-center")

    return cards_ui, fig_uf, tabela_uf_ui, fig_lingua, fig_hist, fig_box, tabela_stats_ui, tabela_outliers_ui
# %%

#Rodar aplicativo
if __name__ == '__main__':
    app.run(debug=True, use_reloader=False, jupyter_mode="external")