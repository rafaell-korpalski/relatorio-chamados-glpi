#!/usr/bin/env python3
"""
Relatório de Chamados GLPI — análise de um CSV exportado do GLPI.

Lê um arquivo CSV de chamados (exportação típica do GLPI, com separador
';' ou ',') e gera um relatório com indicadores úteis para a rotina de
suporte N1:

- Total de chamados
- Contagem por status, por prioridade e por categoria
- Chamados abertos x encerrados
- Tempo médio de solução (quando há data de abertura e de solução)
- Lista dos chamados críticos/urgentes que ainda estão abertos

A saída é exibida no console e salva em um arquivo Markdown.

Usa somente a biblioteca padrão do Python 3.

Uso:
    python3 relatorio_chamados.py chamados_exemplo.csv
    python3 relatorio_chamados.py chamados.csv --saida relatorio.md
"""

import argparse
import csv
import os
import sys
from collections import Counter
from datetime import datetime

# Status considerados "encerrados" (o chamado não exige mais ação do suporte)
STATUS_ENCERRADOS = {"solucionado", "fechado", "resolvido", "cancelado", "encerrado"}

# Prioridades consideradas críticas para o relatório de urgências
PRIORIDADES_CRITICAS = {"muito alta", "urgente", "crítica", "critica", "principal"}

# Formatos de data aceitos (o GLPI costuma exportar AAAA-MM-DD HH:MM:SS)
FORMATOS_DATA = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
    "%Y-%m-%d",
)


def interpretar_data(texto):
    """Converte um texto em datetime, tentando os formatos conhecidos.

    Devolve None quando o campo está vazio ou em formato desconhecido,
    para que um registro ruim não derrube o relatório inteiro.
    """
    texto = (texto or "").strip()
    if not texto:
        return None
    for formato in FORMATOS_DATA:
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            continue
    return None


def detectar_separador(caminho):
    """Detecta se o CSV usa ';' (comum em exportações BR do GLPI) ou ','."""
    with open(caminho, encoding="utf-8-sig") as arquivo:
        primeira_linha = arquivo.readline()
    return ";" if primeira_linha.count(";") > primeira_linha.count(",") else ","


def carregar_chamados(caminho):
    """Carrega os chamados do CSV, com tratamento de erros básico."""
    if not os.path.exists(caminho):
        print(f"Erro: arquivo não encontrado: {caminho}", file=sys.stderr)
        sys.exit(1)

    separador = detectar_separador(caminho)
    with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=separador)
        if not leitor.fieldnames:
            print("Erro: o CSV está vazio ou sem cabeçalho.", file=sys.stderr)
            sys.exit(1)
        chamados = [linha for linha in leitor if any((v or "").strip() for v in linha.values())]

    if not chamados:
        print("Erro: o CSV não contém nenhum chamado.", file=sys.stderr)
        sys.exit(1)

    # Aviso (sem interromper) se alguma coluna esperada estiver faltando
    esperadas = {"ID", "Título", "Status", "Prioridade", "Categoria",
                 "Data de abertura", "Data de solução"}
    faltantes = esperadas - set(leitor.fieldnames)
    if faltantes:
        print(f"Aviso: colunas não encontradas no CSV: {', '.join(sorted(faltantes))}")
    return chamados


def analisar(chamados):
    """Calcula todos os indicadores a partir da lista de chamados."""
    por_status = Counter((c.get("Status") or "Sem status").strip() for c in chamados)
    por_prioridade = Counter((c.get("Prioridade") or "Sem prioridade").strip() for c in chamados)
    por_categoria = Counter((c.get("Categoria") or "Sem categoria").strip() for c in chamados)

    encerrados = sum(qtd for status, qtd in por_status.items()
                     if status.strip().lower() in STATUS_ENCERRADOS)
    abertos = len(chamados) - encerrados

    # Tempo de solução: só entram chamados com as duas datas preenchidas
    tempos_horas = []
    for chamado in chamados:
        abertura = interpretar_data(chamado.get("Data de abertura"))
        solucao = interpretar_data(chamado.get("Data de solução"))
        if abertura and solucao and solucao >= abertura:
            tempos_horas.append((solucao - abertura).total_seconds() / 3600)

    tempo_medio_horas = sum(tempos_horas) / len(tempos_horas) if tempos_horas else None

    criticos_abertos = [
        c for c in chamados
        if (c.get("Prioridade") or "").strip().lower() in PRIORIDADES_CRITICAS
        and (c.get("Status") or "").strip().lower() not in STATUS_ENCERRADOS
    ]

    return {
        "total": len(chamados),
        "por_status": por_status,
        "por_prioridade": por_prioridade,
        "por_categoria": por_categoria,
        "abertos": abertos,
        "encerrados": encerrados,
        "tempo_medio_horas": tempo_medio_horas,
        "qtd_com_tempo": len(tempos_horas),
        "criticos_abertos": criticos_abertos,
    }


def _secao_contagem(titulo, contador):
    """Monta linhas de texto de uma contagem ordenada (maior -> menor)."""
    linhas = [titulo]
    for item, qtd in contador.most_common():
        linhas.append(f"  - {item}: {qtd}")
    return linhas


def gerar_texto(dados, nome_arquivo):
    """Gera o relatório em texto puro (usado no console)."""
    linhas = []
    linhas.append("=" * 65)
    linhas.append("RELATÓRIO DE CHAMADOS — GLPI")
    linhas.append(f"Arquivo analisado: {nome_arquivo}")
    linhas.append(f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    linhas.append("=" * 65)
    linhas.append(f"\nTotal de chamados: {dados['total']}")
    linhas.append(f"Chamados abertos:   {dados['abertos']}")
    linhas.append(f"Chamados encerrados: {dados['encerrados']}")

    if dados["tempo_medio_horas"] is not None:
        horas = dados["tempo_medio_horas"]
        linhas.append(
            f"Tempo médio de solução: {horas:.1f} h "
            f"(~{horas / 24:.1f} dia(s), base: {dados['qtd_com_tempo']} chamado(s) com solução)"
        )
    else:
        linhas.append("Tempo médio de solução: sem dados suficientes (faltam datas de solução)")

    linhas.append("")
    linhas += _secao_contagem("Chamados por status:", dados["por_status"])
    linhas.append("")
    linhas += _secao_contagem("Chamados por prioridade:", dados["por_prioridade"])
    linhas.append("")
    linhas += _secao_contagem("Chamados por categoria:", dados["por_categoria"])

    linhas.append("\nChamados críticos/urgentes ABERTOS:")
    if dados["criticos_abertos"]:
        for c in dados["criticos_abertos"]:
            linhas.append(
                f"  ⚠ #{c.get('ID', '?')} [{c.get('Prioridade', '')}] {c.get('Título', '')} "
                f"— Status: {c.get('Status', '')} | Aberto em: {c.get('Data de abertura', '')}"
            )
    else:
        linhas.append("  Nenhum. 👍")
    return "\n".join(linhas)


def gerar_markdown(dados, nome_arquivo):
    """Gera o mesmo relatório em Markdown, para salvar em arquivo."""
    linhas = []
    linhas.append("# Relatório de Chamados — GLPI")
    linhas.append("")
    linhas.append(f"- **Arquivo analisado:** `{nome_arquivo}`")
    linhas.append(f"- **Gerado em:** {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    linhas.append("")
    linhas.append("## Resumo")
    linhas.append("")
    linhas.append(f"| Indicador | Valor |")
    linhas.append(f"|---|---|")
    linhas.append(f"| Total de chamados | {dados['total']} |")
    linhas.append(f"| Abertos | {dados['abertos']} |")
    linhas.append(f"| Encerrados | {dados['encerrados']} |")
    if dados["tempo_medio_horas"] is not None:
        horas = dados["tempo_medio_horas"]
        linhas.append(f"| Tempo médio de solução | {horas:.1f} h (~{horas / 24:.1f} dia(s)) |")
    linhas.append("")

    for titulo, contador in (
        ("Chamados por status", dados["por_status"]),
        ("Chamados por prioridade", dados["por_prioridade"]),
        ("Chamados por categoria", dados["por_categoria"]),
    ):
        linhas.append(f"## {titulo}")
        linhas.append("")
        linhas.append("| Item | Quantidade |")
        linhas.append("|---|---|")
        for item, qtd in contador.most_common():
            linhas.append(f"| {item} | {qtd} |")
        linhas.append("")

    linhas.append("## Chamados críticos/urgentes abertos")
    linhas.append("")
    if dados["criticos_abertos"]:
        linhas.append("| ID | Prioridade | Título | Status | Abertura |")
        linhas.append("|---|---|---|---|---|")
        for c in dados["criticos_abertos"]:
            linhas.append(
                f"| {c.get('ID', '')} | {c.get('Prioridade', '')} | {c.get('Título', '')} "
                f"| {c.get('Status', '')} | {c.get('Data de abertura', '')} |"
            )
    else:
        linhas.append("Nenhum chamado crítico/urgente aberto. 👍")
    linhas.append("")
    return "\n".join(linhas)


def main():
    parser = argparse.ArgumentParser(description="Gera relatório de chamados exportados do GLPI")
    parser.add_argument("csv", help="Arquivo CSV exportado do GLPI")
    parser.add_argument("--saida", default="relatorio.md", help="Arquivo Markdown de saída (padrão: relatorio.md)")
    args = parser.parse_args()

    chamados = carregar_chamados(args.csv)
    dados = analisar(chamados)

    print(gerar_texto(dados, os.path.basename(args.csv)))

    with open(args.saida, "w", encoding="utf-8") as arquivo:
        arquivo.write(gerar_markdown(dados, os.path.basename(args.csv)))
    print(f"\nRelatório Markdown salvo em: {args.saida}")


if __name__ == "__main__":
    main()
