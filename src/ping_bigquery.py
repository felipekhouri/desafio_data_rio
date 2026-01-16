from google.cloud import bigquery


def main():
    client = bigquery.Client()

    query = """
    SELECT
      COUNT(*) AS total
    FROM `datario.adm_central_atendimento_1746.chamado`
    WHERE data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)
    """

    job = client.query(query)
    result = job.result()

    for row in result:
        print("Total de chamados (últimos 7 dias):", row["total"])


if __name__ == "__main__":
    main()
