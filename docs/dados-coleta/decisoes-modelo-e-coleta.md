# Decisões sobre o modelo de dados e a coleta

Registro das decisões discutidas até 19/11/2026 para estruturar o banco e o coletor do Radar Legislativo. As decisões combinam as necessidades do grupo, a documentação oficial da Câmara dos Deputados e amostras consultadas da API. As amostras não comprovam completude histórica nem estabilidade permanente da fonte.

O modelo correspondente está em [Radar_Legislativo_2026-06-21T21_25_04.207Z.json](./Radar_Legislativo_2026-06-21T21_25_04.207Z.json). O nome do arquivo foi preservado; sua data não representa a data desta revisão. O JSON é um modelo de esquema PostgreSQL, com metadados do diagrama, e não uma carga de dados legislativos.

## Contexto e responsabilidades

O TCC é desenvolvido em grupo. O trabalho tratado aqui abrange o coletor, a estrutura de dados e a preparação para executar banco e coletor em uma VPS. Backend Django e frontend são responsabilidades de outros dois integrantes.

O objetivo é disponibilizar uma base que permita aos colegas desenvolver API e telas. O produto também consultará legislaturas anteriores, por isso o esquema deve preservar contexto histórico e não apenas o cadastro atual dos parlamentares.

A divisão prevista é: API da Câmara → coletor Python → PostgreSQL → backend Django → frontend React. No ponto 7 foi aprovada a responsabilidade do módulo de dados pelas migrations das 19 tabelas do modelo, usando Alembic. O Django consumirá as tabelas legislativas sem gerenciar seu ciclo de vida e terá migrations próprias apenas para suas tabelas de aplicação.

## Situação do trabalho

| Ponto | Assunto | Situação |
|---|---|---|
| 1 | Pendências da API: efeitos de votações, relações entre proposições e cobertura histórica | Revisão inicial concluída e decisões registradas no JSON; limitações conhecidas abaixo |
| 2 | Datas e fusos horários | Política definida e representada no JSON |
| 3 | Identificação e deduplicação | Estratégia implementada e testada no modo amostra; ampliar evidência histórica |
| 4 | Revisão final do esquema | Ajustes estruturais registrados no JSON |
| 5 | Controle da coleta | Auditoria, estados, bloqueio e retomada implementados para a amostra; expansão pendente |
| 6 | Carga inicial e atualizações | Primeira amostra implementada e aferida; descoberta histórica e agendamento pendentes |
| 7 | Integração com Django | Migrations e permissões iniciais de dados implementadas; aplicação remota e integração das contas Django pendentes |
| 8 | Preparação da VPS | Compose e contas de dados preparados e testados localmente; implantação remota e acesso do grupo pendentes; 8.3 adiado |

Antes desses oito pontos, revisamos as entidades centrais e os vínculos entre parlamentares, proposições, tramitações e votações. Essas decisões estão detalhadas a seguir.

**Estado de implementação:** o esquema SQLAlchemy Core e a migration Alembic `0001` já foram criados e validados em PostgreSQL 16 temporário, conforme a seção 17. O coletor manual da primeira amostra também foi implementado e validado com dados reais, conforme a seção 18. A configuração de implantação e as permissões por conta foram preparadas e testadas localmente (seção 19); a aplicação e validação na VPS continuam pendentes. A validação do banco não testa a importação do JSON no editor de diagrama.

## 1. Identidade do parlamentar e histórico

### Decisão

Separar a identidade do deputado de sua participação em legislaturas e das mudanças registradas pela fonte:

| Tabela | Responsabilidade |
|---|---|
| `parlamentar` | ID da Câmara, nome civil e dados de apresentação mais recentes disponíveis |
| `legislatura` | ID e datas de início e fim do período |
| `parlamentar_legislatura` | Associação única entre deputado e legislatura |
| `parlamentar_historico` | Eventos recebidos de histórico, com partido, UF, nomes, situação e condição eleitoral |
| `partido` | Cadastro por ID da Câmara, sem substituir os valores históricos recebidos |

Retiramos `id_partido`, `sigla_uf` e `id_legislatura` de `parlamentar`. Nome parlamentar, foto e e-mail nessa tabela representam os valores mais recentes disponíveis; os eventos preservam seus próprios valores. O nome do cadastro pode ser nulo, como observado em uma listagem histórica; o coletor deverá tentar complementar pelo detalhe sem inventar nome.

### Motivo

Uma pessoa participa de várias legislaturas e pode mudar de partido dentro da mesma legislatura. Sobrescrever seu partido no cadastro não permite atribuir corretamente os dados antigos ao contexto recebido na fonte.

No [histórico de Acácio Favacho](https://dadosabertos.camara.leg.br/api/v2/deputados/204379/historico), a amostra consultada apresenta PROS na posse de 2019 e alteração para MDB em 2022, ambas na legislatura 56.

A proposta inicial de guardar períodos em `parlamentar_vinculo` foi substituída por eventos em `parlamentar_historico`: a API não fornece um término explícito para cada vínculo. Derivar períodos exigirá regras adicionais; participação em legislatura, evento histórico e exercício contínuo do mandato não são equivalentes.

### Cuidados

- O histórico pode ter campos nulos e não vir em ordem cronológica global.
- `partido_id` no histórico é opcional e depende de URI disponível e vínculo validado.
- Preservamos `uri_partido` e `sigla_partido` originais. Encontramos URI ausente e divergências entre siglas e URIs em respostas históricas; não resolver identidade apenas por sigla.
- A [listagem da legislatura 56](https://dadosabertos.camara.leg.br/api/v2/deputados?idLegislatura=56&itens=2) retornou o mesmo deputado mais de uma vez. Deduplicar pessoas pelo ID e associações pelo par parlamentar/legislatura.
- Não impor que a data de todo evento esteja dentro do período da legislatura, pois a fonte apresenta inconsistências que precisam ser preservadas e sinalizadas.

## 2. Votações, objetos possíveis e proposições afetadas

### Decisão

Remover `proposicao_id` de `votacao` e criar duas associações independentes, com os nomes escolhidos pelo grupo:

| Tabela | Campo de origem | Significado |
|---|---|---|
| `votacao_objeto` | `objetosPossiveis` | Proposições candidatas a serem o objeto efetivamente votado |
| `votacao_proposicao` | `proposicoesAfetadas` | Proposições afetadas pela votação |

Cada tabela possui ID local, FK para votação, FK para proposição e unicidade no par `(votacao_id, proposicao_id)`.

### Motivo

Uma proposição pode participar de várias votações. Na direção inversa, a fonte pode fornecer vários objetos possíveis e várias proposições afetadas para uma votação. Guardar uma única FK em `votacao` perderia dados e confundiria os papéis.

A Câmara define um único objeto efetivo por votação, mas esclarece que sua identificação pode ser imprecisa ou não estar cadastrada. Portanto, não selecionaremos automaticamente um candidato como objeto confirmado, mesmo quando a lista contiver um único item. Ver [explicação oficial sobre votações](https://dadosabertos.camara.leg.br/howtouse/2020-02-07-dados-votacoes.html).

Na amostra de [2344938-60](https://dadosabertos.camara.leg.br/api/v2/votacoes/2344938-60), havia 64 objetos possíveis e uma proposição afetada. Em [2336624-10](https://dadosabertos.camara.leg.br/api/v2/votacoes/2336624-10), um parecer constava como objeto possível e uma sugestão legislativa como afetada.

`aprovacao` permanece opcional. Valor ausente não deve virar `false`; ausência de aprovação também não deve ser apresentada automaticamente como rejeição, pois a interpretação depende do resultado e de suas limitações.

## 3. Tramitações

### Decisão

- Manter o ID local e acrescentar unicidade em `(proposicao_id, sequencia)`.
- Tratar essa combinação como chave operacional, sem alegar garantia documental de estabilidade após correções.
- Renomear `relator_id` para `ultimo_relator_id`, preservando sua FK.
- Adicionar `uri_orgao` além da sigla.
- Permitir `cod_situacao` e `descricao_situacao` nulos.

### Motivo

Nas quatro amostras iniciais, totalizando 214 tramitações, não houve sequências repetidas dentro da mesma proposição. Porém, há lacunas e a sequência não acompanha necessariamente a ordem cronológica.

Data, órgão e tipo não identificam um evento: as sequências 110 e 111 do [histórico do PL 3287/2012](https://dadosabertos.camara.leg.br/api/v2/proposicoes/535373/tramitacoes) compartilham esses valores, mas têm despachos diferentes.

O campo fornecido é `uriUltimoRelator`. Não é seguro apresentá-lo como identificação comprovada do relator responsável por cada evento. A URI de órgão preserva uma identificação mais precisa que a sigla isolada.

Uma consulta posterior às [tramitações do parecer 2443113](https://dadosabertos.camara.leg.br/api/v2/proposicoes/2443113/tramitacoes) revelou situação nula, corrigindo uma obrigatoriedade que a amostra inicial não havia questionado.

### Regra prevista para atualização

Consultar o histórico completo da proposição, validar sequências e atualizar os registros existentes para capturar correções. Não buscar apenas sequências maiores que a última coletada. Em colisão ambígua, preservar o conjunto anterior e registrar a inconsistência. Não excluir automaticamente registros ausentes da resposta.

## 4. Campos das proposições

### Decisões

- Preservar data e hora da apresentação, em vez de descartar o horário usando apenas `DATE`; a política final de original e instante UTC está na seção de datas.
- Permitir `cod_situacao` nulo, acompanhando `statusProposicao.codSituacao`.
- Adicionar `cod_tipo`, `descricao_tipo` e `ementa_detalhada` como opcionais.
- Manter `ano` inteiro e aceitar `0` quando recebido; não inferir um ano a partir da data de apresentação.
- Manter `keywords` como texto opcional, preservando o conteúdo original sem depender de separação por vírgulas.
- Manter `url_inteiro_teor` opcional.

### Motivo

O [parecer 2443113](https://dadosabertos.camara.leg.br/api/v2/proposicoes/2443113) exemplifica ano zero, situação nula e informações complementares ausentes. Já o [projeto 174841, de 1988](https://dadosabertos.camara.leg.br/api/v2/proposicoes/174841), foi consultado sem URL de inteiro teor. Esses casos não devem levar o coletor a inventar valores para satisfazer o esquema.

## 5. Autores e temas

### Autores

Adicionamos `uri_autor` e `cod_tipo` em `proposicao_autor`, mantendo `parlamentar_id` opcional. A URI pode identificar um deputado ou uma entidade institucional; extrair o ID de parlamentar somente quando a URI identificar um deputado e o vínculo for validado. Não associar autores apenas pelo nome.

As amostras distinguiram [um deputado como autor](https://dadosabertos.camara.leg.br/api/v2/proposicoes/535373/autores) e [o Poder Executivo](https://dadosabertos.camara.leg.br/api/v2/proposicoes/2344938/autores). Preservar também a descrição `tipo`, além do código.

`proponente` continua `BOOLEAN`, com conversão explícita de `0` e `1` pelo coletor. O par `(proposicao_id, ordem_assinatura)` permanece chave operacional; se houver a mesma ordem com conteúdos conflitantes na resposta, registrar o problema sem escolher arbitrariamente um autor.

### Temas

Mantivemos a estrutura de `tema` e `proposicao_tema`, incluindo a unicidade no par proposição/tema. Preservar `relevancia: 0`, sem tratá-lo como ausência ou inventar uma escala de importância.

Listas vazias resultam em nenhuma associação; não fabricar tema para preencher a tabela. Exemplos: [proposição com três temas](https://dadosabertos.camara.leg.br/api/v2/proposicoes/2344938/temas) e [proposição sem temas](https://dadosabertos.camara.leg.br/api/v2/proposicoes/174841/temas).

## 6. Votos e contexto recebido da fonte

### Decisão

Em `voto`, preservar os valores recebidos em `deputado_` por meio de `nome_parlamentar`, `uri_parlamentar`, `sigla_partido`, `uri_partido`, `sigla_uf` e `legislatura_id`, todos opcionais. O último possui FK para `legislatura`.

Permitir `parlamentar_id` nulo para não descartar registros históricos sem identificação completa. Manter unicidade por votação/parlamentar para os identificados; a estratégia complementar de coleta é descrita adiante.

### Motivo e limites

Os dados recebidos com o voto não devem ser substituídos pelo cadastro atual do deputado. Eles preservam o contexto da resposta, sem constituir garantia independente de que todos os campos históricos da fonte estejam corretos.

A amostra de [votos de 2344938-60](https://dadosabertos.camara.leg.br/api/v2/votacoes/2344938-60/votos) continha 399 registros sem IDs de deputados repetidos. A [documentação da Câmara](https://dadosabertos.camara.leg.br/howtouse/2020-02-07-dados-votacoes.html) registra limitações de identificação em conjuntos históricos.

Preservar o texto de `tipo_voto`, sem restringi-lo a uma lista fechada. Não gerar votos de ausência para deputados não listados. A presença de votos individuais, sozinha, não permite classificar uma votação como nominal ou simbólica.

## 7. Efeitos registrados das votações — ponto 1.1

Adicionamos `votacao.efeitos_registrados` como `JSONB` opcional e sem valor padrão. A [OpenAPI oficial](https://dadosabertos.camara.leg.br/api/v2/api-docs), no esquema `EfeitosRegistrados`, define uma lista com datas, descrições do resultado, abertura/apresentação e referências a proposições, sem ID próprio por efeito.

As amostras consultadas retornaram listas vazias. Por isso, optamos por preservar a estrutura original, sem criar prematuramente uma tabela e uma chave para cada item.

| Valor | Significado adotado |
|---|---|
| SQL `NULL` | Informação ainda não coletada |
| `[]` | Consulta realizada e lista vazia recebida |
| Lista preenchida | Objetos recebidos da Câmara |

Não usar JSON `null` em lugar de SQL `NULL`, nem interpretar lista vazia como ausência de efeitos legislativos. O campo complementa `votacao_proposicao`. Uma normalização futura dependerá de amostras preenchidas e das necessidades de consulta. Falhas e atualizações devem preservar o valor anterior; o controle de tentativas e seu vínculo com o item estão definidos nos subitens 5.1 e 5.2.

## 8. Relações entre proposições — ponto 1.2

Adicionamos `proposicao_relacionada`, com duas FKs para `proposicao` e unicidade em `(proposicao_id, proposicao_relacionada_id)`.

Ela representa a direção observada na consulta: se `/proposicoes/A/relacionadas` retorna B, registrar A → B, sem fabricar B → A. O endpoint não informa um tipo específico de relação. Não inferir apensação, substituição ou outra classificação com base apenas no tipo da proposição.

As amostras retornaram 21 relacionadas para [535373](https://dadosabertos.camara.leg.br/api/v2/proposicoes/535373/relacionadas), 117 para [2344938](https://dadosabertos.camara.leg.br/api/v2/proposicoes/2344938/relacionadas), dez para [15054](https://dadosabertos.camara.leg.br/api/v2/proposicoes/15054/relacionadas) e nenhuma para [2443113](https://dadosabertos.camara.leg.br/api/v2/proposicoes/2443113/relacionadas).

Preservamos também `uri_prop_principal`, `uri_prop_anterior` e `uri_prop_posterior` como `TEXT` opcionais em `proposicao`. Vieram nulos nas amostras verificadas, inclusive em proposições com relacionadas; não substituem `/relacionadas`. Não criamos FKs nem significados adicionais por inferência para esses campos.

Para resolver as FKs da associação, a carga poderá precisar buscar proposições fora de seu período inicial. A expansão e seus limites iniciais estão definidos nos subitens 6.3 e 6.4.

## 9. Cobertura histórica — ponto 1.3

A existência de dados antigos não comprova cobertura completa. A [documentação de proposições](https://dadosabertos.camara.leg.br/swagger/api.html?tab=staticfile) informa registros parciais de 1934–1945, tipos que poderiam se tornar normas entre 1946–2000 e dados de todos os tipos desde 2001. Isso não garante que todos os campos de cada registro estejam preenchidos.

Verificamos casos que afetam a coleta:

- O [histórico de 1516](https://dadosabertos.camara.leg.br/api/v2/deputados/1516/historico) associa um evento de 2023 à [legislatura 48, de 1987–1991](https://dadosabertos.camara.leg.br/api/v2/legislaturas/48).
- Uma [consulta filtrada pela legislatura 48](https://dadosabertos.camara.leg.br/api/v2/deputados?idLegislatura=48&itens=2) retornou um item com `idLegislatura: 49` e nome nulo. Preservar o filtro solicitado e o conteúdo efetivamente recebido na rastreabilidade; não assumir que coincidem.
- A [votação 18792-8, de 1991](https://dadosabertos.camara.leg.br/api/v2/votacoes/18792-8), não informa data de registro. Tornamos o campo opcional e não o preencheremos usando a data de ocorrência. Seu endpoint de votos retornou lista vazia na consulta realizada.

Consequências: acompanhar cobertura por conjunto e período, distinguir falha de informação indisponível, preservar inconsistências e não usar listas vazias como prova de completude ou ausência de atividade. Os controles operacionais estão modelados no ponto 5; as métricas específicas de cobertura e o recorte inicial serão detalhados no ponto 6.

## 10. Datas e fusos horários — ponto 2

### Política final

Padronizar em UTC os instantes conhecidos, preservando o original quando a origem temporal não for confirmada.

| Informação | Representação |
|---|---|
| Datas sem horário, como início/fim de legislatura e ocorrência da votação | `DATE` |
| Instante com offset válido explícito ou fuso de origem confirmado para o campo/período | `TIMESTAMPTZ`, usando conexão e serialização em UTC |
| Horário da fonte sem fuso confirmado | Texto original preservado e instante convertido SQL `NULL` |
| Horários operacionais do coletor | Instantes conhecidos em UTC; campos a definir no ponto 5 |

Os cinco pares já presentes no modelo são:

| Tabela | Instante opcional | Valor textual original |
|---|---|---|
| `parlamentar_historico` | `data_hora` | `data_hora_original` |
| `proposicao` | `data_apresentacao` | `data_apresentacao_original` |
| `proposicao_tramitacao` | `data_hora` | `data_hora_original` |
| `votacao` | `data_hora_registro` | `data_hora_registro_original` |
| `voto` | `data_registro_voto` | `data_registro_voto_original` |

### Por que mudamos a proposta inicial

Primeiro consideramos manter os horários recebidos em `TIMESTAMP WITHOUT TIME ZONE`. Depois adotamos a padronização dos instantes confirmados em UTC, conciliando esse objetivo com a incerteza da fonte: os campos existentes passaram a `TIMESTAMPTZ` opcional e receberam campos `_original` em `TEXT`.

Isso preserva a string original, sua precisão e eventual offset. Não acrescentar `Z` ou presumir horário de Brasília. Se houver confirmação de uma região IANA, usar suas regras históricas; não aplicar deslocamento fixo a todos os anos. Horários ambíguos ou inexistentes sem resolução permanecem sem instante convertido.

Não substituir horário ausente pelo horário da coleta. Não tratar `00:00` automaticamente como meia-noite historicamente comprovada. `data` da votação representa ocorrência; `data_hora_registro` representa registro no sistema e pode ser diferente ou inexistente.

`TIMESTAMPTZ` preserva o instante, mas não o nome do fuso original. Ver [tipos temporais do PostgreSQL 16](https://www.postgresql.org/docs/16/datatype-datetime.html). O backend deverá respeitar a distinção entre original e instante, conforme o [suporte a fusos do Django](https://docs.djangoproject.com/en/6.0/topics/i18n/timezones/).

## 11. Identificação e deduplicação — ponto 3

### Registros com identificador ou chave operacional

| Dados | Chave |
|---|---|
| Partido, parlamentar, legislatura, proposição e votação | ID da Câmara |
| Tema | Código da Câmara |
| Participação em legislatura e demais associações | Pares de IDs com índice único |
| Tramitação | Proposição + sequência, sujeita à validação já descrita |
| Autor | Proposição + ordem de assinatura, sujeita à validação já descrita |
| Voto com deputado identificado | Votação + parlamentar |

Repetir a coleta deverá atualizar o registro correspondente, sem criar cópia. Atualizações por conflito de chave poderão usar os mecanismos do [PostgreSQL](https://www.postgresql.org/docs/16/sql-insert.html).

### Eventos sem ID e votos sem deputado identificado

Adicionamos `chave_coleta` obrigatória em `parlamentar_historico` e `voto`:

- No histórico: assinatura determinística do conteúdo original completo do evento mais número de ocorrência entre conteúdos idênticos, no escopo do parlamentar.
- No voto identificado: chave baseada no ID do deputado, no escopo da votação.
- No voto sem identificação: assinatura do conteúdo original completo mais número de ocorrência, no escopo da votação.

Usar namespaces distintos para as estratégias de voto. A assinatura não depende da posição geral na resposta, da ordem das propriedades, dos horários convertidos para UTC ou de metadados locais. Preservar diferenças dos valores originais. Uma confirmação posterior de fuso não deve alterar a identidade de um registro.

O número de ocorrência preserva a quantidade de registros exatamente iguais na resposta; não afirma que eles sejam eventos legislativos distintos confirmados. O algoritmo, sua versão e a normalização exata ainda devem ser definidos e testados na implementação.

Há índices únicos em `(parlamentar_id, chave_coleta)` no histórico e `(votacao_id, chave_coleta)` nos votos. Mantivemos o índice de votação/parlamentar: ele protege os votos identificados, mas sozinho não cobre os casos nulos, segundo as [regras de unicidade do PostgreSQL](https://www.postgresql.org/docs/16/ddl-constraints.html).

### Reconciliação e `ativo`

Também adicionamos `ativo`, obrigatório e com padrão `true`, às duas tabelas. Ele significa que o registro integra o conjunto atual validado da fonte; não significa exercício de mandato, presença ou validade jurídica do voto.

- Obter e validar a resposta completa antes de reconciliar, incluindo todas as páginas quando houver.
- Falhas, respostas parciais e colisões ambíguas preservam o conjunto anterior.
- Lista vazia exige validação de completude e consistência antes de desativar registros.
- Registros que deixam o conjunto validado ficam inativos; reaparecimentos reativam a mesma chave.
- Correções do conteúdo de um evento sem ID podem gerar nova chave e inativar a versão anterior.
- Voto com deputado identificado é atualizado na mesma linha, respeitando a unicidade existente.
- Se a fonte passar a identificar um voto antes sem ID, reconciliar as versões para não contar ambos.
- Consultas correntes devem filtrar `ativo = true`.

Isso não constitui uma trilha completa de auditoria de todas as versões de cada linha: votos identificados podem ser atualizados. A retenção das respostas e o histórico das execuções serão tratados no ponto 5. A reconciliação deverá ser atômica e controlar concorrência, a detalhar nos pontos 5 e 6.

## 12. Revisão final do esquema — ponto 4

### Campos e exclusões

- `parlamentar.nome` passou a ser opcional para aceitar a ausência observada na fonte.
- Todas as 20 FKs usam exclusão `RESTRICT`. Removemos o `CASCADE` de votação para votos para exigir tratamento explícito das dependências em exclusões físicas.
- `partido.url_logo` e `parlamentar.url_foto` passaram de `VARCHAR(255)` para `TEXT`, alinhados às demais URLs, sem limite arbitrário de 255 caracteres.

`RESTRICT` não impede atualização de dados ou desativação pelo campo `ativo`. Também não cria desativação lógica nas tabelas que não possuem esse campo.

### Índices adicionais

Criamos índices simples nas 11 FKs sem um índice iniciado pelo campo:

| Tabela | Campo |
|---|---|
| `parlamentar_historico` | `legislatura_id` |
| `parlamentar_historico` | `partido_id` |
| `parlamentar_legislatura` | `legislatura_id` |
| `proposicao_autor` | `parlamentar_id` |
| `proposicao_relacionada` | `proposicao_relacionada_id` |
| `proposicao_tema` | `cod_tema` |
| `proposicao_tramitacao` | `ultimo_relator_id` |
| `votacao_objeto` | `proposicao_id` |
| `votacao_proposicao` | `proposicao_id` |
| `voto` | `legislatura_id` |
| `voto` | `parlamentar_id` |

O PostgreSQL não cria automaticamente índices nas colunas que referenciam outra tabela. Evitamos duplicar índices já cobertos pela primeira coluna de uma chave existente. Ver [restrições](https://www.postgresql.org/docs/16/ddl-constraints.html) e [índices compostos](https://www.postgresql.org/docs/16/indexes-multicolumn.html). A adequação às consultas reais ainda deverá ser medida com dados e planos de execução.

### Validações `CHECK`

O modelo registra quatro expressões, a aplicar ao gerar o SQL ou as migrations:

| Campo | Expressão | Objetivo |
|---|---|---|
| `legislatura.data_fim` | `data_fim >= data_inicio` | Evitar período invertido |
| `votacao.efeitos_registrados` | `jsonb_typeof(efeitos_registrados) = 'array'` | Aceitar lista JSON quando preenchido; SQL `NULL` continua permitido |
| `parlamentar_historico.chave_coleta` | `chave_coleta ~ '[^[:space:]]'` | Exigir conteúdo além de espaços em branco |
| `voto.chave_coleta` | `chave_coleta ~ '[^[:space:]]'` | Exigir conteúdo além de espaços em branco |

Mantivemos ano zero, situações opcionais e instantes UTC nulos. Não criamos restrições que descartem registros por inconsistências históricas conhecidas da Câmara.

## 13. Controle da coleta — ponto 5

O controle operacional foi dividido em três subitens:

| Subitem | Assunto | Situação |
|---|---|---|
| 5.1 | Execuções e unidades de trabalho | Decisão aprovada e registrada no JSON |
| 5.2 | Respostas originais, erros e rastreabilidade | Decisão aprovada e registrada no JSON |
| 5.3 | Retomada e controle de concorrência | Política definida e registrada no JSON; protocolo de bloqueios a implementar |

### 5.1. Execuções e unidades de trabalho

Adicionamos duas tabelas operacionais, sem alterar as tabelas legislativas:

| Tabela | Responsabilidade |
|---|---|
| `coleta_execucao` | Uma rodada do coletor, com seu recorte, configuração, versão e resultado geral |
| `coleta_item` | Uma unidade completa de trabalho daquela rodada, como histórico de um deputado ou tramitações de uma proposição |

Uma execução pode representar a atualização de uma legislatura. Cada item representa um conjunto que será obtido, validado e gravado; inclui todas as páginas necessárias, em vez de representar uma única requisição HTTP. As requisições e novas tentativas terão rastreabilidade própria no subitem 5.2.

#### Campos de `coleta_execucao`

| Campo | Tipo | Decisão |
|---|---|---|
| `id` | `BIGINT`, PK gerada localmente | Identifica a rodada |
| `tipo` | `VARCHAR(32)`, obrigatório | `carga_inicial`, `atualizacao` ou `reprocessamento` |
| `parametros` | `JSONB`, obrigatório, padrão `{}` | Objeto com recorte solicitado, filtros e configuração relevante; sem credenciais |
| `status` | `VARCHAR(32)`, obrigatório | `em_execucao`, `sucesso`, `parcial`, `falha` ou `interrompida`; padrão `em_execucao` |
| `iniciado_em` | `TIMESTAMPTZ`, obrigatório | Instante conhecido de início; padrão `CURRENT_TIMESTAMP`, com conexão e serialização em UTC |
| `finalizado_em` | `TIMESTAMPTZ`, opcional | Instante de encerramento; nulo enquanto não encerrada |
| `versao_coletor` | `TEXT`, obrigatório e não vazio | Identificação da versão efetivamente executada, como commit ou versão de build |

Preservar os parâmetros solicitados permite comparar o recorte pretendido com o conteúdo retornado. A versão do coletor ajuda a investigar diferenças de comportamento entre rodadas; modificações locais precisam ser identificadas quando existirem.

Uma execução parcialmente concluída pode conservar resultados confirmados de alguns itens e registrar a falha ou inconsistência dos demais. Não haverá uma transação única para toda a rodada. Sucesso geral exige conclusão do escopo previsto e de sua descoberta, evitando marcar como completa uma execução que deixou de descobrir parte das tarefas. As regras de agregação dos estados estão definidas no subitem 5.3.

#### Campos de `coleta_item`

| Campo | Tipo | Decisão |
|---|---|---|
| `id` | `BIGINT`, PK gerada localmente | Identifica a unidade de trabalho |
| `execucao_id` | `BIGINT`, FK obrigatória | Associa o item à rodada, com exclusão `RESTRICT` |
| `recurso` | `TEXT`, obrigatório e não vazio | Nome estável do conjunto, como histórico parlamentar, tramitações ou votos |
| `chave_recurso` | `TEXT`, obrigatório e não vazio | Identificação do alvo, como ID do deputado, proposição ou votação |
| `parametros` | `JSONB`, obrigatório, padrão `{}` | Objeto com filtros específicos efetivamente usados pelo item |
| `status` | `VARCHAR(32)`, obrigatório | `pendente`, `em_execucao`, `sucesso`, `falha`, `inconsistente` ou `interrompido`; padrão `pendente` |
| `iniciado_em` | `TIMESTAMPTZ`, opcional | Instante conhecido de início; nulo antes de iniciar |
| `finalizado_em` | `TIMESTAMPTZ`, opcional | Instante conhecido de encerramento |
| `registros_recebidos` | `BIGINT`, opcional | Total de registros da resposta completa, sem contar novamente novas tentativas HTTP; nulo se o conjunto completo não foi obtido e contado |
| `registros_inseridos` | `BIGINT`, obrigatório, padrão `0` | Inserções confirmadas na gravação do item |
| `registros_atualizados` | `BIGINT`, obrigatório, padrão `0` | Atualizações efetivas confirmadas na gravação do item |
| `registros_desativados` | `BIGINT`, obrigatório, padrão `0` | Desativações confirmadas na gravação do item |

`chave_recurso` identifica a unidade de trabalho e não é a `chave_coleta` de um registro legislativo. Uma página e uma nova tentativa de requisição também não mudam, por si só, a identidade do conjunto processado. A identidade completa e o índice único que considera filtros distintos foram acrescentados no subitem 5.3.

#### Validação, contadores e índices

Uma resposta HTTP 200 não basta para marcar sucesso. É necessário obter o conjunto completo, validar seu conteúdo e confirmar sua gravação. Dados, contadores de escrita e status de sucesso devem ser confirmados de forma atômica por item. Operações revertidas e tentativas repetidas não incrementam os contadores de escrita.

O estado `falha` distingue problemas de execução ou comunicação; `inconsistente` identifica conteúdo recebido que impede atualizar com segurança. Em ambos os casos, preservar o conjunto legislativo anterior afetado, sem impedir que itens independentes concluam. Registros de tentativas, mensagens de erro, dados parciais e interrupções estão detalhados nos subitens 5.2 e 5.3.

Contadores recebidos nulos não significam zero. Zero representa um conjunto completo vazio, sujeito às validações já acordadas antes de qualquer desativação. Os critérios de contagem de reativações e de registros sem mudanças serão definidos na implementação.

O modelo inclui `CHECK` para os valores de tipo/status, parâmetros como objetos JSON, textos identificadores não vazios, contadores não negativos e encerramento não anterior ao início. Esses controles não implementam sozinhos uma máquina de estados nem a recuperação após uma parada abrupta.

Criamos índices em `coleta_execucao(iniciado_em)`, `coleta_item(execucao_id, status)` e `coleta_item(recurso, chave_recurso)`. O índice iniciado por `execucao_id` também cobre a nova FK, sem índice simples redundante. Esses índices iniciais são não únicos; o índice único de tarefa e as regras de concorrência, reserva e retomada foram acrescentados no subitem 5.3.

### 5.2. Respostas originais, erros e rastreabilidade

Adicionamos `coleta_requisicao` para registrar cada tentativa HTTP e `coleta_ocorrencia` para registrar problemas e decisões de processamento. O encadeamento principal é execução → item → requisições; ocorrências podem se referir à execução inteira ou detalhar um item e uma requisição.

#### Campos de `coleta_requisicao`

| Campo | Tipo | Decisão |
|---|---|---|
| `id` | `BIGINT`, PK gerada localmente | Identifica a tentativa HTTP |
| `item_id` | `BIGINT`, FK obrigatória | Item que motivou a requisição |
| `numero_tentativa` | `INTEGER`, obrigatório, positivo | Sequência de tentativas HTTP dentro do item, incluindo páginas diferentes e repetições |
| `metodo` | `TEXT`, obrigatório, padrão `GET` | Método efetivamente solicitado |
| `url` | `TEXT`, obrigatório e não vazio | URL solicitada, incluindo query efetivamente utilizada |
| `parametros` | `JSONB`, obrigatório, padrão `{}` | Objeto com os filtros e a paginação efetivamente usados |
| `iniciado_em` | `TIMESTAMPTZ`, obrigatório, padrão `CURRENT_TIMESTAMP` | Instante conhecido de início em UTC |
| `finalizado_em` | `TIMESTAMPTZ`, opcional | Instante conhecido de encerramento em UTC |
| `status` | `VARCHAR(32)`, obrigatório | `em_execucao`, `respondida`, `falha` ou `interrompida`; padrão `em_execucao` |
| `status_http` | `INTEGER`, opcional | Código recebido, entre 100 e 599; nulo quando não disponível |
| `cabecalhos_resposta` | `JSONB`, opcional | Objeto com cabeçalhos úteis selecionados explicitamente |
| `corpo_resposta` | `TEXT`, opcional | Texto recebido sem interpretar e reserializar o JSON |
| `erro_tipo` | `TEXT`, opcional | Tipo ou código do problema técnico da tentativa |
| `erro_mensagem` | `TEXT`, opcional | Diagnóstico técnico da tentativa |
| `utilizada_na_gravacao` | `BOOLEAN`, obrigatório, padrão `false` | Indica resposta completa e validada usada como entrada da gravação confirmada |

Cada nova tentativa cria uma linha; não sobrescreve a anterior. O par `(item_id, numero_tentativa)` é único e seu índice também cobre a FK. O número não é o número da página: a primeira chamada, a repetição após timeout e a consulta à página seguinte recebem números distintos. A alocação da sequência sob propriedade exclusiva e a criação de novos itens nas retomadas estão definidas no subitem 5.3.

O registro deve ser criado antes da chamada HTTP. `respondida` significa recebimento completo da resposta e pode incluir HTTP 4xx/5xx, HTML ou JSON inválido; não significa sucesso do item. Uma falha de transporte pode deixar corpo parcial e código disponível. Uma interrupção identificada será registrada como tal; o tratamento de processos que morrem sem encerrar registros pertence ao subitem 5.3.

#### Por que preservar o corpo como texto

O texto sem reserialização permite inspecionar tanto respostas JSON quanto HTML de erro ou JSON inválido. `JSONB` não preserva espaços, ordem de propriedades nem chaves repetidas, conforme a [documentação do PostgreSQL 16](https://www.postgresql.org/docs/16/datatype-json.html). Não duplicamos automaticamente o corpo inteiro em outro campo JSONB.

`TEXT` preserva o conteúdo textual decodificado, não uma reprodução exata dos bytes HTTP ou da compressão. Não fabricar conteúdo quando a decodificação falhar; registrar o diagnóstico. Se a implementação exigir preservação binária, será necessário ampliar essa decisão explicitamente.

SQL `NULL` significa corpo não recebido ou não disponível. Uma string vazia representa corpo recebido vazio; não usar `{}` ou `[]` como substituto. Corpo parcial não pode ser selecionado como entrada da gravação. A política futura de retenção deverá distinguir descarte de corpo e ausência original; até sua definição não há exclusão automática autorizada por este modelo.

Os cabeçalhos serão selecionados por lista de permissão, incluindo `Content-Type`, `Content-Encoding`, `ETag`, `Last-Modified`, `Retry-After` e identificadores de correlação aprovados. Não copiar cookies ou credenciais. URLs, parâmetros e mensagens também não devem registrar segredos. Nulo indica cabeçalhos não recebidos; objeto vazio indica recebimento sem campos selecionados.

#### Respostas utilizadas e transações

Primeiro persistir a resposta e seus diagnósticos em uma transação independente da gravação legislativa. Depois, com o conjunto completo validado, confirmar dados, contadores, sucesso do item e `utilizada_na_gravacao = true` na mesma transação de aplicação. Tentativas descartadas permanecem registradas com a marca falsa, mesmo quando retornaram HTTP 200.

A marca pode ser verdadeira quando o processamento confirmou que os dados já estavam iguais; ela identifica a entrada efetivamente utilizada e não apenas respostas que produziram inserções ou atualizações. Seu `CHECK` exige `status = 'respondida'`, mas validação do conteúdo, seleção das páginas e consistência com o estado do item ainda são responsabilidades transacionais do coletor.

Se a gravação legislativa for revertida, os dados anteriores e a marca de utilização permanecem como antes, e as respostas já persistidas continuam disponíveis para investigar ou reprocessar. Falha de gravação deve gerar diagnóstico fora da transação revertida.

#### Campos de `coleta_ocorrencia`

| Campo | Tipo | Decisão |
|---|---|---|
| `id` | `BIGINT`, PK gerada localmente | Identifica o evento de processamento |
| `execucao_id` | `BIGINT`, FK obrigatória | Rodada à qual a ocorrência pertence |
| `item_id` | `BIGINT`, FK opcional | Unidade de trabalho associada, quando existir |
| `requisicao_id` | `BIGINT`, FK opcional | Tentativa associada, quando aplicável |
| `registrado_em` | `TIMESTAMPTZ`, obrigatório, padrão `CURRENT_TIMESTAMP` | Registro em UTC |
| `nivel` | `VARCHAR(32)`, obrigatório | `informacao`, `aviso` ou `erro` |
| `etapa` | `VARCHAR(32)`, obrigatório | `comunicacao`, `interpretacao`, `validacao` ou `gravacao` |
| `codigo` | `TEXT`, obrigatório e não vazio | Código estável do evento, a catalogar na implementação |
| `mensagem` | `TEXT`, obrigatório e não vazio | Descrição legível do problema ou decisão |
| `detalhes` | `JSONB`, obrigatório, padrão `{}` | Objeto com contexto estruturado, sem duplicar o corpo completo da resposta |

Por exemplo, tramitações distintas com a mesma sequência e conteúdos incompatíveis geram ocorrência de validação, mesmo que todas as chamadas HTTP tenham sido respondidas. Ocorrências também permitem explicar descarte de respostas e decisões de preservação do conjunto anterior.

Quando houver `requisicao_id`, exigir também `item_id`. A requisição deve pertencer a esse item e o item à execução informada. **As FKs simples do diagrama não garantem essa consistência cruzada.** A implementação deverá garanti-la por validação transacional ou restrições adicionais na geração SQL/migrations. O `CHECK` atual cobre apenas a exigência local de item quando há requisição.

Todas as quatro novas FKs usam `RESTRICT`. Criamos índices em `coleta_ocorrencia(execucao_id, registrado_em)`, `coleta_ocorrencia(item_id)` e `coleta_ocorrencia(requisicao_id)`. Além das FKs, o modelo registra validações de objetos JSON, valores de nível/etapa/status, tentativa positiva, código HTTP, textos não vazios e ordem dos horários.

Uma ocorrência de erro não determina automaticamente falha definitiva: uma tentativa posterior pode recuperar o trabalho. Diagnósticos devem sobreviver ao rollback da aplicação dos dados. Recuperação, concorrência, número máximo de tentativas e prazos não são implementados pelas novas tabelas; são assuntos do subitem 5.3 e do ponto 6. Retenção dos corpos, arquivamento e capacidade em disco serão definidos antes da operação na VPS.

### 5.3. Retomada e controle de concorrência

Decidimos retomar trabalho em uma nova execução, preservar as execuções anteriores e serializar a coleta de conjuntos que possam se sobrescrever. O modelo acrescenta campos e referências para esse protocolo; ele não cria os bloqueios nem executa a recuperação por si só.

#### Novos campos

| Tabela | Campo | Decisão |
|---|---|---|
| `coleta_execucao` | `origem_execucao_id` | FK opcional para a execução que motivou o reprocessamento |
| `coleta_execucao` | `descoberta_concluida` | Booleano obrigatório, padrão `false`; só permite sucesso após persistir todo o escopo previsto |
| `coleta_execucao` | `worker_id` | Identificador opcional da instância do coordenador; novo a cada início de processo |
| `coleta_execucao` | `heartbeat_em` | Último sinal conhecido do coordenador, `TIMESTAMPTZ` opcional em UTC |
| `coleta_item` | `chave_tarefa` | Identidade lógica obrigatória e versionada, `VARCHAR(67)` |
| `coleta_item` | `origem_item_id` | FK opcional para o item anterior que motivou o reprocessamento |
| `coleta_item` | `worker_id` | Instância que assumiu a unidade de trabalho; preservada após o término |
| `coleta_item` | `heartbeat_em` | Último sinal conhecido do processamento, `TIMESTAMPTZ` opcional em UTC |

As duas FKs de origem usam `RESTRICT` e possuem índices. Os `CHECK` locais impedem referência ao próprio ID; a implementação deve também exigir origem anterior, encadeamento acíclico e, no item, mesma identidade lógica e execução de origem correspondente. Filtros diferentes representam outra tarefa: registrar a relação com o trabalho antigo em uma ocorrência, sem fingir uma retomada idêntica.

#### Identidade e filtros imutáveis

Criamos unicidade em `(execucao_id, chave_tarefa)`. Isso impede inserir a mesma tarefa duas vezes na mesma rodada e permite executá-la novamente em outra rodada.

A identidade v1 é `v1:` seguida do SHA-256 hexadecimal do objeto canônico com `recurso`, `chave_recurso` e `parametros` lógicos efetivos. A serialização de referência é:

```python
conteudo = {
    "recurso": recurso,
    "chave_recurso": chave_recurso,
    "parametros": parametros_logicos,
}
canonico = json.dumps(
    conteudo,
    sort_keys=True,
    separators=(",", ":"),
    ensure_ascii=False,
    allow_nan=False,
).encode("utf-8")
chave_tarefa = "v1:" + hashlib.sha256(canonico).hexdigest()
```

Resolver parâmetros herdados da execução antes de criar o item. Guardar no item somente o escopo lógico efetivo e imutável; página, tamanho de página e cursor de transporte ficam nas requisições. Preservar ordem de arrays, tipos numéricos e valores; não presumir equivalência entre filtros diferentes. Essa definição identifica a representação lógica escolhida e não promete identificar todas as consultas semanticamente equivalentes.

Ao encontrar uma chave existente, comparar os componentes canônicos antes de reutilizar o item. Uma colisão divergente deve gerar inconsistência, nunca unir tarefas. Não usar `hash()` do Python como identidade persistente ou chave de bloqueio. Mudanças no algoritmo exigem nova versão e decisão de migração, em vez de recalcular silenciosamente identidades existentes.

#### Reserva do trabalho e exclusão concorrente

Há duas proteções complementares, a implementar no PostgreSQL:

1. Bloqueio curto da linha do item, por exemplo `FOR UPDATE SKIP LOCKED`, para impedir dois trabalhadores de reservarem a mesma linha.
2. Advisory lock exclusivo de sessão para o conjunto de escrita, mantido desde antes da primeira consulta HTTP até confirmar ou encerrar o item.

A chave do conjunto usa o recurso e seu alvo, sem filtros de recorte e sem ID da execução. Assim, duas execuções com filtros diferentes não podem reconciliar simultaneamente os votos de uma mesma votação ou o histórico de um mesmo deputado. A chave de tarefa distingue o trabalho lógico; a chave de bloqueio protege o conjunto compartilhado.

O protocolo de reserva deve bloquear uma linha candidata, tentar adquirir o lock do conjunto sem esperar e confirmar `worker_id`, `iniciado_em`, `heartbeat_em` e `status = 'em_execucao'` em transação curta. Se o conjunto estiver ocupado ou a reserva falhar, liberar qualquer lock adquirido e deixar o item pendente. Confirmar que a execução ainda aceita trabalho sob a coordenação correspondente. Não manter uma transação aberta durante chamadas HTTP.

As chaves numéricas dos advisory locks devem ser derivadas deterministicamente de uma serialização com namespace, separando coordenação da execução e conjuntos de escrita. Uma possibilidade é interpretar os primeiros oito bytes de SHA-256 como inteiro de 64 bits com sinal. Colisões de lock apenas devem serializar trabalho adicional; não determinam identidade nem autorizam compartilhamento de dados. Fixar e testar essa função no coletor.

Manter uma conexão dedicada durante a posse de um lock de sessão, usando transações curtas nela. Não devolvê-la a pool nem utilizá-la para processar dois itens ao mesmo tempo. Locks de sessão sobrevivem a commit e rollback; liberar explicitamente ao encerrar, inclusive em caminhos de exceção. Consultar a [documentação de bloqueios](https://www.postgresql.org/docs/16/explicit-locking.html#ADVISORY-LOCKS) e das [funções de advisory lock](https://www.postgresql.org/docs/16/functions-admin.html#FUNCTIONS-ADVISORY-LOCKS).

Se a conexão se perder, o trabalhador perde a autorização para continuar aquele item: não reconectar silenciosamente e gravar o resultado pela nova conexão. Descartar essa tentativa de publicação e passar pelo protocolo de recuperação. A transação legislativa e a confirmação de sucesso devem ocorrer na mesma sessão proprietária. Essa regra impede que um trabalhador antigo publique depois de outro assumir o conjunto.

Recursos diferentes que escrevam conjuntos sobrepostos precisam compartilhar o mesmo escopo de bloqueio ou adquirir os bloqueios necessários em ordem determinística. O mapeamento completo depende dos recursos e da expansão da carga, a detalhar no ponto 6. O coletor inicial pode ser sequencial; isso não elimina a proteção contra duas instâncias ou disparos simultâneos.

#### Heartbeat e detecção de interrupções

`worker_id` e `heartbeat_em` são informações de diagnóstico, não uma concessão de posse que outro processo possa tomar após um prazo. Atualizar o heartbeat pelo relógio do banco em UTC; frequência, limites de suspeita e timeouts HTTP ficam configuráveis, com valores iniciais aprovados no subitem 6.4.

Para recuperar um item suspeito, tentar adquirir o mesmo lock de conjunto. Se estiver ocupado, não assumir que o proprietário morreu. Com o lock disponível, bloquear e reler a linha: se ela já terminou, respeitar o resultado; se continua em execução sem proprietário, encerrar como `interrompido`, fechar tentativas ainda abertas e registrar ocorrência. O horário de encerramento é o da detecção, e não uma estimativa inventada do instante da queda.

O coordenador também mantém lock exclusivo de sessão no ID da execução. Um recuperador só pode assumir sua coordenação após adquirir esse lock. Heartbeat antigo não basta. Antes de encerrar uma execução órfã, verificar os itens ainda sob propriedade ativa: não marcar a rodada como encerrada enquanto algum trabalhador ainda possa publicar. O novo coordenador pode acompanhar esse encerramento, sem reabrir uma execução já terminal.

Se o cliente não souber se um commit foi confirmado, consultar novamente o estado persistido antes de decidir reprocessar. Dados, seleção de respostas, contadores e sucesso do item são confirmados juntos; não deduzir falha apenas da perda da resposta ao commit.

#### Retomada após falha

Uma repetição HTTP transitória pode continuar no mesmo item enquanto sua propriedade estiver mantida. Ela cria outra `coleta_requisicao`, com próximo número positivo. A alocação é feita sob propriedade exclusiva e protegida pelo índice único existente; não reiniciar a sequência dentro do mesmo item.

Depois de falha final, inconsistência ou interrupção, criar nova execução de tipo `reprocessamento`, com `origem_execucao_id`. Copiar somente o trabalho não concluído que deva ser repetido, em novos itens com a mesma identidade e `origem_item_id`. Preservar filtros, tentativas, contadores, estados e ocorrências anteriores. Uma execução interrompida pode ter itens ainda pendentes: eles permanecem sem início fictício na rodada antiga e são copiados para a nova quando necessário.

Não reabrir estados terminais e não zerar tentativas para simular uma nova rodada. Itens que já tiveram sucesso não são copiados automaticamente como falha; uma atualização deliberada posterior continua permitida como outra execução. Inconsistências determinísticas não devem provocar repetição infinita: reprocessar apenas depois de mudança da fonte, correção do coletor ou decisão explícita registrada.

Na retomada, buscar o conjunto desde a primeira página e validar todas as páginas da nova coleta. Não misturar páginas antigas com novas nem usar a última página recebida como prova de continuidade: a fonte pode ter mudado entre as tentativas. Respostas anteriores permanecem para auditoria. Reprocessamento offline de respostas arquivadas é uma funcionalidade futura e exigirá manifesto explícito do conjunto completo utilizado.

O ponto de retomada inicial é a unidade completa validada e gravada, não uma página HTTP. A paginação da fonte pode mudar mesmo durante uma rodada; validações de completude e limites para reconciliação continuam necessárias no ponto 6. Nada neste protocolo garante snapshot remoto consistente sem apoio da própria API.

#### Encerramento e índices

O fluxo do item é `pendente → em_execucao → sucesso/falha/inconsistente/interrompido`. Execuções terminais não aceitam novas reservas. Pendentes em uma execução interrompida não são executados depois do encerramento; são candidatos à nova rodada. Ocorrências guardam os motivos da transição.

Para encerrar a execução, concluir a descoberta ou registrar por que ela não concluiu e garantir que não restam trabalhadores ativos:

- `sucesso`: descoberta concluída e todos os itens concluídos com sucesso; escopo vazio exige validação e ocorrência explícita.
- `parcial`: existem sucessos confirmados, mas parte do escopo ou dos itens não concluiu com sucesso.
- `falha`: encerramento por problema não recuperado sem resultado útil confirmado.
- `interrompida`: o motivo do encerramento foi parada antes de concluir, ainda que alguns itens tenham sucesso. Preservar os resultados parciais nos itens; o motivo de interrupção tem prioridade sobre o resumo `parcial`.

Enquanto houver coordenação, descoberta ou trabalho ativo, manter `em_execucao`. Encerrar e selecionar novos itens deve ser sincronizado pela coordenação e por transações curtas; essas condições cruzadas não são garantidas por `CHECK` no diagrama.

Adicionamos índices de origem, índices `(status, heartbeat_em)` nas duas tabelas e o índice único `(execucao_id, chave_tarefa)` nos itens. O `CHECK` de `descoberta_concluida` impede sucesso com a descoberta marcada como incompleta. As outras invariantes, imutabilidade da identidade e a consistência cruzada das ocorrências permanecem requisitos do SQL/migrations e do coletor, com testes de concorrência e interrupção antes da operação na VPS.

## 14. Carga inicial e atualizações — ponto 6

### 6.1. Escopo da primeira entrega

O grupo aprovou começar com uma base que permita ao responsável pelo backend e ao responsável pelo frontend desenhar API e telas sobre a estrutura definida. A primeira entrega não depende de carregar previamente todo o acervo histórico da Câmara; seu recorte deve ser explícito e expansível.

| Dimensão | Escopo aprovado |
|---|---|
| Legislaturas | 55, 56 e 57 |
| Tipos principais | PL, PLP, PEC e MPV |
| Critério de inclusão das principais | Apresentadas ou com atividade no período escolhido, incluindo proposições antigas que tramitaram ou foram votadas nesse período |
| Tipos acessórios | Pareceres, emendas, requerimentos e outras proposições necessárias para representar os vínculos encontrados |
| Votações | Todos os órgãos disponíveis no recorte, incluindo Plenário e comissões |
| Referências externas ao período ou aos tipos principais | Buscar quando necessárias para completar os relacionamentos; identificar sua inclusão por dependência |
| Objetivo imediato | Oferecer uma estrutura e uma primeira base verificável para desenvolvimento da API e das telas |

Não associar cada proposição a uma única legislatura com base apenas no ano de apresentação: uma proposição pode atravessar vários períodos. Uma proposição incluída por dependência também não significa que toda sua legislatura ou seu tipo esteja integralmente coberto pela carga.

O recorte é configuração da execução, não restrição estrutural do banco. A primeira versão poderá ser ampliada para outras legislaturas ou tipos sem redefinir as tabelas de domínio. Nenhuma nova tabela ou coluna foi necessária para registrar essa decisão; os parâmetros gerais e os filtros efetivos de cada item já têm representação em `coleta_execucao` e `coleta_item`.

Os filtros de apresentação e de atividade precisam ser tratados separadamente. A [OpenAPI oficial](https://dadosabertos.camara.leg.br/api/v2/api-docs) distingue `ano`, `dataApresentacaoInicio` e `dataApresentacaoFim` de `dataInicio` e `dataFim` de tramitação. Não basta buscar proposições apresentadas nos anos das legislaturas selecionadas. A descoberta deve considerar também proposições afetadas e possíveis objetos das votações selecionadas, sem confundir o papel dessas associações.

A data de corte deve ser fixada e registrada no início de cada execução; não consultar implicitamente um período futuro apenas porque a legislatura ainda está em andamento. A tradução exata para limites de datas aceitos pelos endpoints será definida junto da estratégia de descoberta e atualização.

O escopo não implica percorrer indefinidamente todas as relações entre proposições. Critérios de expansão, prevenção de ciclos e tratamento de referências não resolvidas estão definidos em 6.3, com limites iniciais em 6.4. Esses limites não podem descartar silenciosamente vínculos nem permitir declarar cobertura completa quando ainda houver dependências pendentes.

A ordem da carga e os critérios da primeira amostra foram aprovados em 6.2, a descoberta e paginação em 6.3, e a estratégia inicial de atualização e os parâmetros operacionais em 6.4. A disponibilidade inicial de registros para desenvolvimento deverá ser comunicada separadamente da conclusão de toda a carga aprovada.

### 6.2. Ordem da carga e primeira amostra para desenvolvimento

O grupo aprovou iniciar por uma amostra pequena que atravesse as relações do modelo, validar esse fluxo e depois expandir a coleta para o escopo de 6.1. Isso permite começar o desenvolvimento de consultas e telas antes do término da carga histórica completa.

| Etapa | Dados | Objetivo |
|---|---|---|
| 1 | Legislaturas, partidos, temas e parlamentares | Disponibilizar cadastros e resolver as referências iniciais |
| 2 | Proposições, autores, temas, tramitações e relacionadas | Validar consultas por proposição, autoria, assunto e andamento |
| 3 | Votações, objetos possíveis, proposições afetadas e votos | Validar resultados e consultas de votos por parlamentar |
| 4 | Ampliação gradual para legislaturas 55–57 e os tipos aprovados | Completar o recorte, acompanhando separadamente a cobertura de cada conjunto |

A ordem é de prioridade, não uma única passagem rígida. A descoberta de uma votação pode revelar uma proposição ainda não conhecida, assim como um voto pode referenciar outro parlamentar. Resolver essas dependências com dados da fonte antes de gravar a associação; não criar nomes, situações ou datas fictícios para satisfazer FKs. Registrar dependências não resolvidas e não declarar aquele conjunto completo.

#### Casos da primeira amostra

- Proposição apresentada antes das legislaturas selecionadas, mas com atividade no período.
- Proposição com autor institucional, sem deputado associado.
- Votação com votos individuais e os contextos recebidos de partido e UF.
- Diferença entre proposição afetada e objeto possível da votação.
- Campos opcionais nulos, ano zero em proposição acessória e conjuntos vazios legitimamente recebidos.

As proposições [535373](https://dadosabertos.camara.leg.br/api/v2/proposicoes/535373) e [2344938](https://dadosabertos.camara.leg.br/api/v2/proposicoes/2344938), com a votação [2344938-60](https://dadosabertos.camara.leg.br/api/v2/votacoes/2344938-60), são candidatas já examinadas na revisão para compor a primeira amostra. Seus IDs não fixam permanentemente o conteúdo da fonte; validar as respostas novamente durante a carga. A seleção completa dos exemplos e seu limite de expansão serão registrados nos parâmetros da execução.

Não é necessário que a amostra técnica cubra integralmente as três legislaturas ou todos os tipos principais antes de ser útil ao desenvolvimento. Sua identificação e seus limites devem ficar explícitos, sem ser apresentada como carga de produção concluída.

#### Critérios de liberação da amostra

Antes de disponibilizar os dados ao grupo, executar o fluxo real contra o banco e verificar que:

1. As entidades e associações selecionadas estão gravadas e suas FKs resolvidas.
2. A repetição da coleta não duplica registros e as alterações da fonte seguem as regras de atualização.
3. Valores nulos, datas originais e instantes sem fuso confirmado seguem a política definida.
4. Execuções, itens, respostas selecionadas e ocorrências permitem explicar o que foi coletado e o que falhou.
5. As consultas correntes de histórico e votos respeitam `ativo = true`, sem contar versões anteriores.

Esses critérios ainda não foram executados: o trabalho atual define o modelo e o plano, não uma carga já realizada. A conclusão da amostra não implica `descoberta_concluida` para uma execução com escopo histórico maior. Se a execução tratar somente da amostra, registrar esse recorte específico em vez de declarar cobertura das três legislaturas.

Não foram necessárias alterações estruturais no JSON para esta decisão. A ordem, a seleção inicial e a expansão são responsabilidades da implementação do coletor e de seus parâmetros.

### 6.3. Descoberta e paginação

O grupo aprovou combinar caminhos de descoberta, dividir consultas por períodos menores e validar explicitamente o término de cada conjunto antes de permitir reconciliação.

#### Caminhos complementares de descoberta

| Conjunto | Estratégia |
|---|---|
| Parlamentares | Consultar cada legislatura selecionada, preservando o filtro solicitado e os valores efetivamente recebidos |
| Proposições principais | Combinar apresentação e atividade no período, sem limitar a descoberta ao ano de apresentação |
| Votações | Consultar o período de todos os órgãos, sem filtrar implicitamente somente Plenário |
| Dependências | Buscar os IDs encontrados em autores, relatores, votos, proposições relacionadas, objetos possíveis e proposições afetadas |

Deduplicar os alvos descobertos pelas identidades definidas anteriormente, preservando o motivo de inclusão no contexto operacional. A descoberta por atividade é um caminho complementar, não garantia de identificar retroativamente toda correção ou toda tramitação ocorrida no passado. Não declarar cobertura integral apenas por concluir uma dessas buscas isoladas.

#### Intervalos de consulta

Começar com intervalos mensais para descoberta de proposições e votações. Registrar os limites de cada intervalo nos parâmetros do item, tornando possível repetir e investigar apenas o trecho afetado. Cortar os intervalos nos limites das legislaturas e na data de corte da execução, sem consultar o futuro.

Os parâmetros devem respeitar a semântica de cada endpoint: datas de apresentação e de atividade não são intercambiáveis, e `/votacoes` documenta que os dois limites devem pertencer ao mesmo ano. Os limites mensais são uma escolha operacional inicial, não uma alegação de limite máximo geral da API. Duplicatas decorrentes de sobreposição dos intervalos devem ser tratadas pela identidade, sem descarte de registros distintos.

Essas consultas usam as datas civis aceitas pelos filtros da fonte; não atribuem um fuso ainda não confirmado aos horários dos eventos. A tradução dos limites de calendário não modifica a política de preservar o original e manter o instante UTC nulo quando necessário.

#### Percurso das páginas

Nos endpoints que suportam paginação, solicitar até 100 registros por página, respeitando os parâmetros efetivamente aceitos. A [OpenAPI oficial](https://dadosabertos.camara.leg.br/api/v2/api-docs) documenta o limite geral de 100 itens por requisição; isso não implica que todos os endpoints tenham paginação ou se comportem da mesma forma.

- Seguir `links` com `rel = next` quando fornecidos, verificando que o destino pertence ao endpoint/conjunto esperado e preserva o escopo da consulta.
- Manter filtros e ordenação entre páginas; solicitar ordenação estável quando o endpoint oferecer essa possibilidade.
- Registrar cada chamada e repetição em `coleta_requisicao`, preservando as respostas recebidas e as selecionadas para processamento.
- Detectar links repetidos, páginas sem avanço, ciclos e respostas incompatíveis com o conjunto esperado. Registrar ocorrência e não marcar o conjunto completo quando o percurso estiver ambíguo.
- Não encerrar somente porque uma página possui menos registros que o solicitado. Validar os indicadores de término documentados e observados para cada endpoint, incluindo a consistência dos links quando existirem.
- Tratar endpoints sem paginação por adaptadores próprios, sem fabricar páginas ou interpretar ausência de `next` em uma resposta inesperada como prova de completude.

Concluir o percurso de páginas não garante snapshot remoto estável: registros podem mudar durante a consulta. Duplicatas, campos conflitantes, contagens inesperadas e sinais de mudança devem ser validados antes de publicar o conjunto. Na retomada após interrupção, buscar novamente desde a primeira página, como definido em 5.3.

#### Expansão e limites

Manter os IDs/alvos já visitados para evitar ciclos na expansão de relações. Buscar os cadastros necessários antes de gravar associações, sem inventar valores para resolver FKs. IDs referenciados podem pertencer a outros tipos ou períodos e serão identificados como dependências, sem ampliar implicitamente a declaração de cobertura.

Aplicar limites configuráveis de expansão. Se um limite de profundidade, volume ou trabalho for alcançado, registrar as dependências que ficaram pendentes e a cobertura incompleta; não descartar os vínculos silenciosamente nem marcar `descoberta_concluida` como verdadeira. Os valores iniciais desses limites estão registrados junto dos demais parâmetros operacionais em 6.4.

#### Descoberta não autoriza desativação global

Uma resposta completa de uma busca filtrada só é completa para o filtro utilizado. Ela não comprova ausência dos registros que ficaram fora do filtro.

Por exemplo, uma consulta de tramitações restrita a um intervalo não permite desativar as tramitações anteriores da proposição. O mesmo vale para votos, vínculos ou associações consultados parcialmente. Somente reconciliar o conjunto exato cuja completude foi validada, preservando dados externos àquele escopo. Se o adaptador não puder determinar esse conjunto com segurança, não desativar registros por ausência.

A conclusão de um intervalo de descoberta e a conclusão dos itens legislativos descobertos são controles diferentes. A execução só pode ser declarada bem-sucedida quando toda a descoberta prevista e seus itens obrigatórios estiverem concluídos, sem dependências pendentes ou limites atingidos que comprometam o escopo anunciado.

Esta decisão não exige novas tabelas ou campos no JSON. Os intervalos, filtros, limites e contexto de dependências cabem nos parâmetros e ocorrências já modelados; seu processamento e as verificações acima ainda precisam ser implementados.

### 6.4. Frequência de atualização, limites e novas tentativas

O grupo aprovou os valores abaixo como configuração operacional inicial. Eles são escolhas do projeto, não limites oficiais nem garantias de disponibilidade ou atualização da Câmara. Todos deverão ser ajustáveis e registrados nos parâmetros efetivos da execução, permitindo reproduzir sua configuração.

#### Cadência e janelas

| Controle | Valor inicial aprovado |
|---|---|
| Atualização incremental | A cada 24 horas |
| Janela de descoberta | Desde o último intervalo concluído, com sobreposição de sete dias |
| Revisão das proposições acompanhadas em tramitação | Semanal |
| Revisão dos conjuntos históricos já carregados | Mensal, distribuída em lotes |
| Processamento inicial | Um trabalhador, com uma chamada HTTP por vez |
| Intervalo mínimo entre chamadas | Um segundo |
| Heartbeat do coordenador e do trabalhador | A cada 15 segundos |
| Suspeita de interrupção | Após 120 segundos sem heartbeat, sempre confirmando propriedade pelos bloqueios |

O marco da descoberta deve representar intervalos efetivamente concluídos para o mesmo recurso e filtros, sem avançar sobre lacunas pendentes. Derivá-lo dos controles e parâmetros persistidos, não do maior ID, maior sequência, data do registro mais recente ou início da última execução. Se não houver marco confiável, usar a carga inicial ou reprocessar a faixa necessária, sem presumir cobertura.

Após uma parada longa, retomar desde o último intervalo concluído com a sobreposição, em vez de consultar somente os sete dias anteriores ao reinício. Respeitar o início do recorte e fixar a data de corte da execução. Sobreposição não autoriza duplicação nem desativação fora do conjunto validado.

Buscas incrementais não garantem encontrar correções antigas ou alterações que não apareçam nos filtros de atividade. A revisão semanal reconsulta as proposições acompanhadas ainda em tramitação; a seleção depende de um mapeamento explícito das situações da fonte, sem confundir situação legislativa com o campo técnico `ativo` dos votos ou eventos. A revisão mensal percorre em lotes os conjuntos históricos já carregados; é uma cadência de revisão e não promessa de que qualquer volume cabe em uma execução.

O agendamento deve respeitar os bloqueios de 5.3 e evitar acumular rodadas equivalentes. Inicialmente haverá somente um trabalhador e uma chamada por vez para o coletor inteiro. A execução de chamadas em paralelo no futuro exigirá um limite agregado, não apenas um segundo de espera em cada processo.

#### Timeouts e classificação de falhas

| Controle | Valor inicial aprovado |
|---|---|
| Timeout de conexão | Dez segundos |
| Timeout de leitura | Sessenta segundos sem receber dados |
| Prazo total de cada tentativa HTTP | Noventa segundos |
| Tentativas de uma chamada lógica | Até cinco, incluindo a primeira |
| Espera entre repetições | Crescente, com variação aleatória |

O [HTTPX](https://www.python-httpx.org/advanced/timeouts/) distingue timeouts de conexão, leitura, escrita e espera por conexão do pool. Seu timeout de leitura é um limite de espera por dados, não um prazo total da requisição. Implementar separadamente o prazo total de noventa segundos, incluindo o processamento de redirecionamentos quando permitido; manter também o limite restante da execução. Não desabilitar os demais timeouts implicitamente.

Repetir automaticamente somente falhas transitórias de conexão, timeouts e HTTP 408, 429, 500, 502, 503 e 504. Cada chamada lógica corresponde ao mesmo pedido, incluindo a página e os filtros; cada repetição cria nova linha em `coleta_requisicao`. Uma página seguinte inicia outra chamada lógica, mas o contador `numero_tentativa` do item continua crescente e não é zerado.

HTTP 400, 401, 403 e 404 exigem tratamento específico, sem repetição cega. Da mesma forma, conflito de dados ou erro determinístico de interpretação não deve ser tratado como simples indisponibilidade transitória. Preservar o conjunto anterior quando não for seguro aplicar os dados, registrar a ocorrência e encerrar o item com o estado apropriado.

Respeitar `Retry-After` válido, tanto quando expresso em segundos quanto como data HTTP. Usar como espera pelo menos o valor informado, além das restrições locais de ritmo; não reduzi-lo para caber no orçamento. Se a espera ultrapassar o orçamento restante, registrar o instante mínimo de uma futura tentativa no contexto operacional e encerrar para reprocessamento posterior. Cabeçalho inválido exige ocorrência e aplicação da espera local, sem inventar uma data de liberação. Ver [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html#name-retry-after) e [HTTP 429 na RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html#section-4).

A fórmula exata de espera crescente e sua variação aleatória será parametrizada e testada na implementação. Ela não pode ignorar `Retry-After`, eliminar o intervalo mínimo entre chamadas ou produzir repetição infinita.

#### Orçamentos de execução e expansão

| Limite | Valor inicial aprovado |
|---|---|
| Tentativas HTTP por execução | Até 5.000, contando falhas, páginas e repetições |
| Duração por execução | Até duas horas |
| Alvos distintos descobertos por execução | Até 10.000 |
| Profundidade de expansão de dependências | Até três níveis |

Aplicar o primeiro limite atingido, sem usá-lo como prova de conclusão. As raízes do recorte têm profundidade zero; suas dependências diretas são nível um. Evitar ciclos e contar alvos pela identidade do recurso/alvo, sem multiplicar a contagem por página ou nova tentativa. Os parâmetros lógicos continuam compondo a identidade das tarefas e não devem ser descartados por essa contagem de volume.

Antes de iniciar uma chamada ou aguardar sua repetição, verificar o orçamento restante. Não permitir que o prazo de noventa segundos ultrapasse o limite temporal restante da execução. O heartbeat deve continuar independente de espera de rede e backoff; se parar, o atraso continua sendo apenas suspeita, e não autorização para tomar o lock.

Quando um limite impedir continuar, encerrar de forma controlada, registrar a causa e os alvos/intervalos pendentes e preservar dados de itens já confirmados. Não publicar o conjunto incompleto nem marcar descoberta completa para um escopo que ficou truncado. Uma parada por orçamento usa o encerramento por interrupção definido em 5.3, mantendo os resultados parciais nos itens; não rotular a execução como sucesso apenas porque consumiu o orçamento.

Alcançar três níveis não permite descartar referências mais profundas silenciosamente. Guardar as dependências pendentes e permitir replanejamento ou ajuste explícito dos limites. Limites podem exigir várias execuções de reprocessamento, conforme o protocolo de origem e retomada, sem reabrir ou apagar as anteriores.

Esta aprovação não cria agendamento, não consulta o histórico completo e não exige novas colunas no JSON. Os valores serão parâmetros do coletor e deverão ser persistidos nas execuções. A primeira amostra deve medir duração, volume, falhas e uso de disco antes de ajustar os valores ou ampliar o processamento.

## 15. Integração com Django e responsabilidade pelas migrations — ponto 7

O grupo aprovou que o módulo de dados mantenha o ciclo de vida das tabelas que modelamos. O backend terá acesso aos dados legislativos pelo ORM do Django, mas não criará nem alterará essas tabelas por suas migrations.

| Responsabilidade | Ferramenta e responsável |
|---|---|
| Criar e alterar as 19 tabelas legislativas e operacionais do modelo | Módulo de dados/coletor, por migrations Alembic versionadas junto ao `data-api` |
| Consultar os dados legislativos para a API | Backend Django, com models `managed = False` |
| Criar e alterar tabelas próprias da aplicação, como usuários e sessões | Migrations do Django, sob responsabilidade do backend |
| Atualizar o contrato de tabelas compartilhadas | Responsável pelos dados, coordenando a mudança com os consumidores e atualizando a documentação |

O [Alembic](https://alembic.sqlalchemy.org/en/latest/) foi escolhido por trabalhar com SQLAlchemy, já declarado entre as dependências do módulo de dados. Após a aprovação, Alembic foi adicionado ao módulo e configurado; a migration inicial foi validada somente em banco temporário local, conforme a seção 17. Nenhuma migration foi aplicada à VPS ou ao banco compartilhado do grupo nesta etapa.

### Uma ferramenta responsável por cada tabela

As migrations Alembic serão a fonte executável de evolução das 19 tabelas aprovadas, seus índices, restrições e relacionamentos. O JSON continuará como representação do modelo e deverá acompanhar as mudanças; ele não será aplicado automaticamente ao iniciar o coletor.

Alembic não deverá administrar tabelas próprias do Django. Seu ambiente e qualquer geração automática de diferenças precisam se limitar explicitamente às tabelas de sua responsabilidade; não interpretar tabelas desconhecidas do backend como candidatas à exclusão. Da mesma forma, o backend não deverá tornar gerenciadas as tabelas que pertencem ao módulo de dados.

Alterações de nome, tipo, nulidade, chave ou significado precisam acompanhar migration revisada, atualização do modelo/documentação e avaliação dos consumidores. Testar as migrations em PostgreSQL antes da aplicação no ambiente compartilhado. Não usar `create_all`, scripts avulsos ou alterações manuais como segundo mecanismo concorrente de evolução do mesmo esquema.

### Consumo pelo Django

O colega responsável pelo backend poderá usar `inspectdb` como ponto de partida, revisando os models e definindo `managed = False` e os nomes explícitos de tabela/coluna. A [documentação do Django](https://docs.djangoproject.com/en/6.0/howto/legacy-databases/) esclarece que a geração por introspecção é um atalho que requer revisão, e que models não gerenciados não controlam criação, alteração ou exclusão das tabelas.

Revisar principalmente PKs que preservam IDs da Câmara, IDs locais autogerados, tipos `BIGINT`, FKs, nulidade, JSONB, instantes com fuso e tabelas associativas explícitas. Não permitir que nomes automáticos do Django apontem para outras tabelas ou criem associações paralelas às já definidas.

`managed = False` **não impede escrita pelo ORM**. O acesso de consulta será garantido por permissões do PostgreSQL, além das convenções do backend. Os detalhes físicos de papéis, schemas, credenciais e implantação serão definidos no ponto 8, sem presumir que todos os serviços usarão a mesma conta de banco.

### Separação de permissões

| Uso | Permissões previstas |
|---|---|
| Aplicação das migrations de dados | Conta de implantação com permissões de criação/alteração apenas no escopo das tabelas administradas pelo módulo de dados |
| Execução do coletor | Leitura e escrita necessárias nas tabelas legislativas e operacionais, sem poder alterar o esquema |
| Consulta da API | Leitura nas tabelas legislativas necessárias à API; sem escrita nessas tabelas |
| Funcionalidades próprias do Django | Leitura/escrita nas tabelas da aplicação e migrations executadas com as permissões adequadas ao seu próprio escopo |

Tabelas operacionais, especialmente corpos HTTP e diagnósticos, não precisam ser expostas à API pública por padrão. Acesso de monitoramento poderá ser concedido explicitamente quando houver uma necessidade definida. Não misturar a conta de aplicação com a conta privilegiada que aplica migrations.

### Contrato inicial a entregar ao responsável pelo backend

- Migrations versionadas e instruções para preparar um banco compatível, distinguindo as migrations de dados das migrations Django.
- Nomes de tabelas/colunas, tipos, FKs, índices e significado dos campos, alinhados ao JSON e a este documento.
- Instruções de conexão por ambiente, sem credenciais incluídas em arquivos versionados.
- Exemplos de consulta e uma primeira amostra carregada de acordo com os critérios de 6.2, quando o coletor estiver implementado.
- Regras de consulta: `ativo = true` para conjuntos correntes de histórico/votos, campos opcionais nulos, ano zero recebido da fonte e distinção entre horário original e instante UTC confirmado.
- Significado separado de objetos possíveis, proposições afetadas, histórico de status e vínculos entre proposições.
- Cobertura e limitações conhecidas da base, sem apresentar a amostra de desenvolvimento como carga histórica completa.

A API e o frontend continuam sob responsabilidade dos outros integrantes. Esta etapa não define seus endpoints ou telas. Mudanças futuras no contrato compartilhado devem ser coordenadas antes de aplicar uma migration que afete o código consumidor.

Não foram necessárias mudanças estruturais no JSON. As migrations de dados e um exemplo de consulta SQLAlchemy já estão disponíveis, conforme a seção 17 e o guia do módulo. Contas, permissões e models de integração Django ainda precisam ser implementados e testados; a decisão de responsabilidade está concluída.

## 16. Preparação da VPS — ponto 8

O ponto foi dividido em ambiente/serviços (8.1), acesso e permissões (8.2), backups/retenção/monitoramento (8.3) e implantação/validação (8.4). Nenhuma conexão ou alteração remota foi realizada.

### 8.1. Recursos e ambiente

O responsável pelos dados informou que a VPS já existe e possui:

| Recurso | Capacidade informada |
|---|---|
| CPU | 2 vCPUs |
| Memória RAM | 4 GB |
| Disco local | 40 GB |
| Tráfego de saída | Franquia informada de 20 TB, com consumo exibido de 0/20 TB no momento da informação |
| Sistema operacional | Ubuntu LTS; versão exata ainda não informada |
| Uso do servidor | Dedicado ao Radar Legislativo |
| Administração dos contêineres | Dokploy, conforme escolha do grupo |

O valor isolado `1.64`, acompanhado de `Usage`, não foi interpretado como CPU, memória ou disco: sua unidade e seu significado não foram esclarecidos. Espaço livre real, arquitetura da CPU, versão exata do Ubuntu e versão/estado da instalação do Dokploy ainda precisam ser verificados antes de executar comandos de implantação. O uso dedicado ao projeto foi confirmado; não há informação que autorize presumir Dokploy já instalado.

O planejamento mantém um trabalhador e uma chamada HTTP por vez, conforme 6.4. Esses recursos não constituem evidência de que toda a carga histórica e sua retenção caibam em disco: medir a primeira amostra, incluindo tabelas, índices, respostas originais, logs e backups. O sistema operacional, as imagens e os serviços de controle do Dokploy também consomem parte da capacidade informada. A [documentação de instalação do Dokploy](https://docs.dokploy.com/docs/core/installation) informa mínimos de 2 GB de RAM e 30 GB de disco para a plataforma; atender a esses mínimos não dimensiona a carga do Radar nem comprova espaço livre suficiente.

A proposta apresentada para a primeira implantação é PostgreSQL 16 com armazenamento persistente, coletor em contêiner com agendamento e execução pontual das migrations Alembic, todos administrados por meio do Dokploy. Backend e frontend continuam sob responsabilidade dos colegas, sem presumir que seus serviços serão implantados nesta VPS nesta etapa. Não acrescentar um segundo painel de administração de contêineres.

Antes da escolha do Dokploy, foi proposto um Compose independente para a VPS, com túnel SSH e publicação do banco somente em loopback. Com a plataforma escolhida, o desenho foi adaptado aos seus serviços e redes em 8.2; não presumir que a opção de porta externa de um banco nativo do Dokploy seja equivalente a uma publicação restrita a loopback.

A proposta inicial era usar PostgreSQL como serviço nativo de banco do Dokploy e o coletor como aplicação ou Compose próprio. Na preparação executável de 19/11/2026, adotamos um Compose exclusivo de dados para administrar ambos pelo Dokploy, conforme a seção 19. A [plataforma oferece bancos, Compose, logs e monitoramento](https://docs.dokploy.com/docs/core/databases). O banco do Radar deve ser independente do banco interno de controle do Dokploy; não usar as credenciais ou tabelas internas da plataforma para os dados legislativos.

O ambiente de implantação do coletor não deve herdar as publicações de portas, montagens do código local ou servidores de desenvolvimento do Compose existente. Usar imagens com dependências travadas e verificar a prontidão e a revisão do esquema antes de coletar. A [documentação do Compose](https://docs.docker.com/compose/how-tos/startup-order/) distingue contêiner iniciado de serviço pronto. Se for usado Compose no Dokploy, seguir suas [regras de volumes e configuração](https://docs.dokploy.com/docs/core/docker-compose), sem montar o checkout efêmero do repositório como armazenamento persistente.

Para backups, distinguir o [backup da própria instalação do Dokploy](https://docs.dokploy.com/docs/core/backups) do [backup do banco PostgreSQL do Radar](https://docs.dokploy.com/docs/core/databases/backups). O primeiro não substitui o segundo. Destino externo, retenção e teste de restauração pertencem ao subitem 8.3, adiado conforme a decisão registrada abaixo; o uso do Dokploy não torna esses controles automaticamente configurados.

Ubuntu LTS, uso dedicado e Dokploy são escolhas confirmadas. O acesso e as permissões foram aprovados em 8.2. O adiamento de 8.3 não impede a implementação e validação local do esquema nem a preparação técnica de 8.4; o tema deverá ser retomado antes da operação contínua com dados que o grupo precise preservar. Na revisão inicial não foram criados Compose de produção, credenciais, agendamentos ou rotinas de backup. A seção 19 registra a preparação posterior do Compose e dos comandos de contas, sem aplicá-los à VPS. As versões instaladas e as condições reais da VPS ainda precisam ser verificadas antes da implantação.

### 8.2. Acesso ao banco e permissões

O grupo aprovou manter o PostgreSQL do Radar sem porta pública. O coletor acessará o banco pela rede interna do Dokploy; o acesso remoto dos integrantes será realizado por túnel SSH, com credenciais individuais e permissões limitadas ao trabalho necessário.

#### Caminho de conexão

```text
Django ou cliente SQL na máquina do integrante
  → porta local do túnel SSH
  → encaminhamento TCP restrito a 127.0.0.1 na VPS
  → rede interna do Dokploy
  → PostgreSQL do Radar
```

O encaminhamento será um serviço conectado à rede interna do banco e publicado somente em loopback na VPS, com destino resolvido pelo nome interno estável do serviço. Ele evita depender do IP transitório de um contêiner e não exige habilitar a porta externa do banco no painel do Dokploy.

A [documentação de conexão do Dokploy](https://docs.dokploy.com/docs/core/databases/connection) diferencia credenciais internas e publicação externa. A publicação do encaminhamento em loopback deve ser verificada na instalação concreta, com testes locais e externos, inclusive IPv6 quando aplicável. Não basta presumir que uma regra de firewall do host ou uma porta externa escolhida no painel restrinja o acesso.

Cada integrante terá sua chave SSH. A conta destinada apenas ao túnel poderá permitir encaminhamento somente para o destino local definido, sem shell administrativo, sudo ou acesso ao Docker. Configurar e testar essa restrição sem afetar a conta de administração da VPS. Não acrescentar VPN nesta primeira implantação; uma necessidade futura será avaliada separadamente.

#### Contas e responsabilidades no PostgreSQL

| Uso | Permissões aprovadas |
|---|---|
| Migrations de dados | Criar e alterar as 19 tabelas legislativas e operacionais sob responsabilidade do Alembic |
| Coletor | Consultar, inserir e atualizar os registros necessários, sem alterar o esquema; exclusão física não é concedida implicitamente |
| API Django | Consultar tabelas legislativas necessárias e escrever nas tabelas próprias da aplicação; sem escrita nos dados legislativos |
| Migrations Django | Criar e alterar somente as tabelas da aplicação, sem administrar as tabelas do Alembic |
| Integrantes do grupo | Contas individuais de consulta com acesso conforme a necessidade; não compartilhar a conta de migrations ou administração |

Separar as contas de implantação das contas de execução dos serviços. Acesso de consulta ao domínio legislativo não implica acesso às tabelas operacionais, corpos HTTP e diagnósticos. Se houver necessidade de monitoramento, conceder explicitamente o acesso correspondente.

As permissões deverão incluir conexão ao banco, uso dos schemas necessários e acesso às sequências dos IDs locais quando houver inserções. Não conceder propriedade das tabelas, criação de objetos ou privilégios de administração às contas comuns apenas para resolver um erro de permissão. O detalhamento físico de papéis, schemas e concessões será versionado junto dos scripts de preparação e verificado em PostgreSQL, conforme a [documentação de privilégios](https://www.postgresql.org/docs/16/ddl-priv.html).

Novas tabelas criadas por migrations precisarão receber as permissões corretas. Concessões padrão não devem expor indiscriminadamente tabelas de coleta à conta da API; manter a separação entre domínio, operação e aplicação já aprovada no ponto 7. Os nomes finais das contas e os mecanismos concretos de concessão serão definidos na implementação, sem senhas no repositório.

#### Uso pelos colegas e validação

Credenciais de desenvolvimento ficam em variáveis locais; credenciais dos serviços ficam na configuração apropriada do Dokploy. Fornecer exemplos sem senhas reais. Models Django com `managed = False` continuam sujeitos às permissões do banco: essa configuração não impede escrita sozinha.

O frontend acessará a API, não o PostgreSQL. Não enviar credenciais do banco ao navegador nem incluí-las no build do frontend.

Antes de liberar o acesso, verificar que:

- O coletor resolve e acessa o banco pela rede interna com sua própria conta.
- Um integrante autorizado consegue consultar pelo túnel com sua conta individual.
- A conta de consulta não consegue alterar dados legislativos ou acessar corpos HTTP sem concessão explícita.
- A conta do coletor não consegue alterar o esquema.
- As ferramentas de migrations não administram tabelas pertencentes à outra ferramenta.
- O banco e o encaminhamento não são acessíveis diretamente pela internet.

Nenhuma conta, chave, encaminhamento ou conexão remota foi configurada nesta revisão. A decisão não exige novas tabelas no JSON; os testes de acesso e a implantação são trabalho pendente de 8.4.

### 8.3. Backups, retenção e monitoramento — adiado

**Decisão do responsável pelo projeto:** adiar a discussão e a implementação deste subitem para priorizar a estrutura executável do banco e a primeira amostra que apoiará o desenvolvimento da API e das telas.

O adiamento não significa que backups sejam desnecessários até existir frontend ou backend. O critério para retomar o tema é a entrada em operação contínua com dados na VPS que o grupo precise preservar. O planejamento detalhado não será exigido para começar a implementar e validar o esquema localmente.

#### Proposta apresentada, ainda não aprovada

Os valores abaixo foram discutidos como proposta e ficam registrados somente como referência para a retomada. Não são parâmetros operacionais aprovados nem tarefas autorizadas de exclusão ou arquivamento.

| Assunto | Proposta apresentada |
|---|---|
| Backup do banco do Radar | Diário em destino externo compatível com S3, adicional antes de migrations |
| Retenção dos backups | 14 cópias diárias e quatro semanais |
| Teste de restauração | Antes da primeira carga relevante e mensalmente, em banco separado |
| Backup da plataforma Dokploy | Separado do banco do Radar, diário e após mudanças importantes |
| Corpos HTTP no PostgreSQL | Manter 30 dias e arquivar os anteriores comprimidos fora da VPS |
| Remoção de corpo já arquivado | Somente após confirmar o arquivo e sua integridade, com referência e metadados preservados |
| Arquivos externos das respostas | Sem exclusão automática inicial; retenção a revisar após medir o volume |
| Disco | Aviso em 70% ocupado e nível crítico em 85% |
| Backup sem sucesso | Sinalização após 26 horas |
| Atualização diária sem conclusão | Sinalização após 48 horas |

Também foi proposta a observação de memória, reinícios, saúde dos serviços, crescimento do banco/respostas, intervalos pendentes e erros recorrentes. Canal de notificação, destino externo, horários e capacidade não foram escolhidos ou configurados.

O arquivamento dos corpos exigiria novos metadados de localização, integridade e horários para não confundir conteúdo removido com conteúdo nunca recebido. **Esses campos não foram adicionados ao JSON.** Permanecem as regras aprovadas anteriormente: preservar respostas e diagnósticos e não excluir automaticamente corpos por idade.

Na retomada, verificar as versões instaladas e os formatos de backup do Dokploy. Sua [documentação de restauração](https://docs.dokploy.com/docs/core/databases/restore) apresenta uso de `--no-acl --no-owner` para PostgreSQL; o procedimento de recuperação precisará reconstruir e testar também as contas e permissões, não apenas os dados. Os prazos e retenções propostos deverão ser reavaliados à luz da primeira amostra e do espaço real disponível.

Nenhuma rotina de backup, agendamento de alertas, contratação de armazenamento, exclusão ou arquivamento foi executada. Após o adiamento, o esquema e a migration inicial foram implementados e validados localmente, conforme a seção 17. A primeira coleta foi validada em banco temporário (seção 18); implantação/validação na VPS continuam pendentes.

## 17. Implementação inicial do esquema e validação local

Após priorizar uma estrutura utilizável pelo grupo, implementamos:

| Artefato | Responsabilidade |
|---|---|
| [Modelos SQLAlchemy Core](../../data-api/radar_data/schema.py) | Definições explícitas das 19 tabelas, 165 colunas, FKs, índices, comentários, defaults e restrições do JSON aprovado |
| [Conexão PostgreSQL](../../data-api/radar_data/database.py) | Exigir `DATABASE_URL` explícita, utilizar psycopg e criar conexões em UTC, sem criar tabelas na inicialização |
| [Escopo de introspecção](../../data-api/radar_data/migration_scope.py) | Restringir a geração automática do Alembic aos nomes administrados pelo módulo de dados |
| [Ambiente Alembic](../../data-api/migrations/env.py) | Aplicar migrations online ou gerar SQL offline, com suporte a conexão de testes |
| [Migration `0001`](../../data-api/migrations/versions/0001_esquema_inicial.py) | Criar o esquema aprovado e permitir reversão em ordem de dependência, sem importar os modelos atuais |
| [Testes](../../data-api/tests/test_database_schema.py) | Validar comportamento no PostgreSQL descartável e configuração da conexão |
| [Guia do módulo](../../data-api/README.md) | Instalação, migrations, consulta, geração de SQL e testes |

Alembic foi adicionado ao `pyproject.toml` e ao lockfile. As definições usam SQLAlchemy Core para permitir consultas e operações SQL explícitas do coletor, sem acoplar a estrutura ao ORM do Django. O JSON foi preservado: não houve mudança nas decisões estruturais para produzir o esquema executável.

IDs recebidos da Câmara exigem valor explícito e não usam geração local. IDs internos usam `Identity`. FKs preservam exclusão `RESTRICT`, e os horários confirmados usam `TIMESTAMPTZ`; campos `_original` continuam em texto. `JSONB(none_as_null=True)` evita converter um `None` Python em JSON `null` quando o contrato exige SQL `NULL`.

O banco recebe uma tabela técnica adicional, `radar_alembic_version`, que não integra as 19 tabelas legislativas/operacionais do modelo. A lista de nomes administrados restringe a introspecção automática; remoções ou renomeações deliberadas exigem migration explícita para que a exclusão de um nome da lista não seja confundida com uma tabela externa. O schema utilizado é o padrão da conexão, sem introduzir uma divisão física de schemas ainda não aprovada.

### Evidência de validação

A migration foi aplicada em PostgreSQL 16 isolado em um contêiner temporário com armazenamento volátil, sem alterar os serviços existentes, o banco compartilhado ou a VPS. Dez testes passaram, cobrindo:

- Correspondência das tabelas/colunas, identidades, nulidade, índices e 27 FKs com o contrato JSON.
- IDs externos obrigatórios e IDs internos autogerados.
- Prevenção de duplicatas, FKs válidas e bloqueio de exclusão de registros referenciados.
- Preservação do texto original, instante desconhecido nulo, ano zero e situação opcional.
- Conexão em UTC e leitura de instantes com offset normalizados.
- Distinção entre SQL `NULL`, lista JSON vazia e conteúdo JSON incompatível.
- Restrições de período, parâmetros, descoberta concluída, contadores, identidade de tarefa e tentativas de requisição.
- Reversão e reaplicação da migration mantendo uma tabela externa com dados, simulando uma tabela da aplicação Django.

`alembic check` não encontrou novas operações entre o banco migrado e os modelos. A geração de SQL offline também foi executada. Essa comparação não substitui testes de restrições: Alembic não detecta automaticamente todas as mudanças possíveis em expressões de `CHECK`.

Os testes de integração exigem `RADAR_TEST_DATABASE_URL` com nome de banco iniciado por `radar_schema_test`, pois o teste de reversão remove e recria o esquema de dados. Sem essa variável, são executados somente os testes de configuração e os demais são sinalizados como pulados. O uso e os limites dessa proteção estão no guia do módulo.

### Limites desta entrega

A entrega inicial do esquema, isoladamente, não implementava os comportamentos do coletor. A seção 18 registra a implementação posterior da amostra. Agendamento e aplicação remota permanecem pendentes; a preparação das contas e privilégios foi adicionada posteriormente na seção 19. A integração Django e sua implantação evoluíram posteriormente; a seção 20 registra a configuração de contas/schema e das imagens web.

Não foram carregados dados da Câmara no banco do grupo. Os testes do esquema utilizaram dados locais temporários; a validação seguinte do coletor também utilizou banco descartável. O subitem 8.3 permanece adiado.

## 18. Coletor manual da primeira amostra

Implementamos `python main.py amostra` no módulo `data-api`. O [guia de execução](../../data-api/README.md) contém os comandos de migration, coleta, retomada e Docker. Esta etapa fornece o caminho executável para popular a estrutura; não inicia a carga histórica completa nem agenda rodadas.

### Escopo e persistência

A amostra consulta as legislaturas 55, 56 e 57, as proposições 535373 e 2344938 e a votação 2344938-60. As proposições incluem autores, temas, tramitações e relações; a votação inclui objetos possíveis, proposições afetadas e votos. São complementados os cadastros necessários às FKs. Proposições relacionadas recebem detalhe, sem expansão recursiva de todos os seus subrecursos. O histórico parlamentar é consultado para autores e relatores das proposições da amostra; não para cada votante.

Cada um dos seis alvos raiz é um item transacional. Respostas textuais, tentativas e diagnósticos são registrados separadamente e sobrevivem ao rollback do domínio. Somente as respostas validadas recebem `utilizada_na_gravacao=true` junto da confirmação dos dados e do sucesso do item. Conteúdo já igual não produz atualização; reativações contam como atualização e saídas do conjunto com `ativo` contam como desativação. Campos temporais preservam o original e só produzem UTC quando há offset explícito.

A assinatura `v1` usa SHA-256 de JSON canônico (chaves ordenadas, Unicode preservado, sem espaços dispensáveis). O número de ocorrência preserva multiplicidade de conteúdos idênticos no histórico e nos votos sem parlamentar identificado. Votos identificados são reconciliados por votação/parlamentar. Conteúdos conflitantes para uma chave, JSON ambíguo, paginação inválida, encolhimento até vazio e remoção de associações sem política de inativação fazem o item falhar, preservando o conjunto anterior. Essas rejeições conservadoras exigem investigação, sem exclusão física automática.

### Execução, limites e retomada

A implementação é sequencial, com intervalo mínimo de um segundo entre chamadas, até cinco tentativas por chamada lógica e espera exponencial com variação aleatória. Respeita `Retry-After`, inclusive entre execuções por consulta ao registro persistido, e os limites aprovados de 5.000 chamadas HTTP, duas horas e 10.000 alvos. A expansão permanece limitada aos caminhos diretos da amostra. Timeouts de conexão/leitura/total são 10/60/90 segundos; heartbeat é atualizado a cada 15 segundos.

Um advisory lock de sessão serializa todas as instâncias do modo amostra, cobrindo também seus cadastros compartilhados. A perda dessa conexão impede a publicação de dados. A revisão Alembic é verificada antes da coleta. `--retomar ID` cria outra execução, vincula os itens à origem, reaproveita os itens concluídos e tenta novamente os pendentes; não reabre itens terminais. A recuperação explícita da origem encerra registros operacionais órfãos sob o mesmo bloqueio. Não há recuperação ou agendamento automático de outras execuções.

A versão executada é identificada por SHA-256 dos módulos Python e do lockfile. O comando retorna um resumo JSON e código de saída conforme o resultado. No Compose local, o coletor usa o perfil manual `coleta`, sem reinício automático. A imagem mantém o ambiente Python fora do diretório montado do projeto. Nenhuma migration é aplicada automaticamente ao coletar. Não houve alteração estrutural no JSON nesta etapa.

### Validação

A suíte completa passou com 26 testes em PostgreSQL 16 temporário. Além dos testes do esquema, cobre idempotência, preservação de duplicatas legítimas, rollback com resposta original preservada, desativação/reativação de votos, respostas vazias e inválidas, paginação, novas tentativas, orçamento, `Retry-After`, retomada, exclusão concorrente e recuperação de execução interrompida. Os testes exigem banco descartável: fazem `TRUNCATE` entre casos e testam reversão de migrations.

Uma carga real da API da Câmara concluiu os seis itens com sucesso: 585 requisições e 1.892 registros de domínio inseridos em aproximadamente dez minutos. Foram obtidos 404 parlamentares, 140 proposições e 399 votos, além de cadastros, históricos e associações necessários. Esses números descrevem esta amostra e não a completude das legislaturas. A repetição local das mesmas respostas reais concluiu os seis itens sem qualquer inserção, atualização ou desativação adicional e sem alteração nas contagens. Essa repetição usou respostas arquivadas, sem novas chamadas à Câmara. A imagem Docker foi construída e seu comando foi validado. Toda a execução ocorreu em PostgreSQL temporário; o banco do grupo e a VPS não foram alterados.

## 19. Preparação executável da implantação no Dokploy

Em 19/11/2026, após o responsável confirmar a reinstalação/configuração do Dokploy com acesso restrito pelo firewall e túnel SSH, preparamos a implantação do módulo de dados. Não houve acesso remoto pela ferramenta nem aplicação destas alterações à VPS. A versão exata do Ubuntu instalado ainda precisa ser conferida; a versão do Dokploy exibida anteriormente foi v0.31.4, sem presumir que seja a versão final reinstalada.

O arquivo [compose.dokploy.yml](../../compose.dokploy.yml) usa o modo Docker Compose do Dokploy, com PostgreSQL 16 persistente e contêiner do coletor disponível para comandos manuais. Essa escolha substitui a proposta de banco nativo do painel por um Compose próprio para banco e coletor, mantendo o PostgreSQL do Radar separado do banco interno da plataforma. O Compose local de desenvolvimento foi preservado; backend e frontend não integram esta implantação.

Nenhum serviço publica portas ou monta o checkout sobre o código da imagem. O volume nomeado do PostgreSQL persiste entre recriações, condicionado à preservação do projeto/volume. O coletor inicia em espera, sem fazer requisições ou aplicar migrations. As tarefas de provisionamento e migration ficam no perfil manual `administracao`, executado com `run` na ordem documentada; não habilitar esse perfil como conjunto de serviços permanentes.

O módulo [radar_data.deployment](../../data-api/radar_data/deployment.py) provisiona contas separadas: `radar_admin` administra o cluster dedicado; `radar_migracao` é proprietária dos objetos Alembic; `radar_coletor` pode consultar/inserir/atualizar as 19 tabelas, utilizar sequências e consultar a revisão; `radar_api` consulta somente as 15 tabelas de domínio. Não são concedidos DELETE/TRUNCATE ao coletor, DDL às contas de execução ou leitura dos quatro conjuntos operacionais à API. A conta da API ainda não cobre escrita nas tabelas próprias do Django; essa divisão será completada com o responsável pelo backend.

As concessões são reaplicadas por lista explícita, junto das migrations na mesma transação, sem expor por default tabelas futuras. As contas não recebem superuser, CREATEDB, CREATEROLE ou associação a papéis privilegiados. O provisionamento recusa contas homônimas não identificadas como pertencentes à implantação e não altera proprietários de objetos existentes. Uma verificação de prontidão testa a revisão e os privilégios do coletor. A coordenação impede migrations durante uma coleta com propriedade ativa.

Os quatro segredos são configurados no Environment do Dokploy, com exemplos vazios em [deploy/dados/.env.example](../../deploy/dados/.env.example), sem credenciais reais versionadas. O coletor recebe somente sua própria senha. A URL é montada pelo programa, tratando caracteres especiais como dados. O comando de operação não imprime senhas nos erros tratados. Credenciais administrativas continuam acessíveis ao administrador do host/painel, que controla Docker.

A suíte completa passou com 34 testes em PostgreSQL 16 descartável. Os oito testes novos cobrem configuração de credenciais, URL com caracteres especiais, coleta completa com usuário restrito, proibições reais de DDL/exclusão, leitura da API sem acesso operacional, preservação de tabelas externas, permissões privadas de tabelas futuras, bloqueio durante coleta, reaplicação de provisionamento e recusa de conta não reconhecida. A imagem foi construída e o Compose validado localmente, incluindo provisionamento/migrations em contêineres, usuário não root, filesystem somente leitura, ausência de carga no startup e persistência de dados após recriar o PostgreSQL. O passo a passo de configuração, comandos e limites está no [guia de implantação](implantacao-dokploy.md).

O firewall limita a exposição, mas não comprova por si só a resolução do incidente reportado pela Hetzner. Teste e declaração de abuso pertencem ao operador e não foram executados por estes scripts. Não incorporamos exclusões, restaurações ou procedimentos de reset do servidor aos comandos de implantação.

## 20. Ampliação da implantação para backend e frontend

A pedido do responsável, o mesmo `compose.dokploy.yml` passou a incluir também backend e frontend. O domínio escolhido para o site é `fluxushub.com.br`; a API usa `/api` na mesma origem, sem necessidade de `api.fluxushub.com.br`. `painel.fluxushub.com.br` fica reservado à instância Dokploy, cuja configuração remota não foi realizada. O [guia completo](../implantacao-dokploy.md) passa a ser a referência principal para a implantação.

O frontend usa um Dockerfile de produção separado, build com `npm ci` e Nginx não root na porta interna 8080. O Nginx serve as rotas React com fallback para a SPA, preserva erros de assets/API e encaminha `/api`, `/admin` e `/static` ao backend interno. A URL de produção é relativa (`/api`), com resolução pela origem do navegador. O lockfile foi sincronizado para incluir as dependências de fonte/ícones já declaradas no projeto e permitir a instalação travada. Nenhum segredo é passado ao build do frontend.

O backend usa Gunicorn e WhiteNoise, com `collectstatic` na construção da imagem. A configuração de produção exige DEBUG desligado, chave exclusiva, hosts explícitos, HTTPS via proxy e cookies seguros. HSTS permanece desabilitado até validar o domínio/HTTPS. O envio de e-mails não faz parte desta versão e está explicitamente desabilitado, sem imprimir conteúdo de mensagens em logs. Esses dois itens geram avisos conhecidos na checagem de deploy; não há backend de e-mail de desenvolvimento em produção. Os Dockerfiles de desenvolvimento foram preservados.

Para respeitar a separação entre ferramentas, as tabelas Django ficam no schema `radar_app`, pertencente a `radar_django_migracao`. A conta de execução `radar_api` recebe escrita somente nesse schema, mantendo apenas SELECT nas 15 tabelas legislativas do `public`. O histórico `radar_app.django_migrations` é protegido contra escrita pelo comando de implantação e permanece protegido após reaplicar o provisionamento. O search_path do Django é `radar_app,public`. O coletor não recebe acesso às tabelas da aplicação, e a conta de migrations Django não pode alterar objetos Alembic. Privilégios padrão de escrita se limitam às tabelas/sequências futuras criadas pelo proprietário Django dentro de `radar_app`; não há default grant amplo no public.

Foi acrescentada a senha `RADAR_DB_DJANGO_MIGRATION_PASSWORD`, além da chave `DJANGO_SECRET_KEY` e da configuração de domínio. O perfil de administração inclui `migrar-backend`, aplicado depois de `preparar` e `migrar`. Não há migrations/coleta automáticas no startup. O provisionamento pode ser reaplicado para acrescentar a conta/schema ao banco da versão anterior sem apagar o volume nem os dados legislativos. Contas individuais e encaminhamento do banco para os integrantes continuam separados deste fluxo.

Nenhum serviço publica portas do host. O frontend compartilha somente a rede web com o backend, e apenas o backend se conecta também à rede de dados. O domínio no Dokploy aponta exclusivamente ao frontend na porta 8080, com Traefik/HTTPS. Abertura de TCP 80/443 para o site não implica abertura de 3000, 5432, 8000 ou 8080. A configuração real de DNS, certificado, firewall e redes deve ser conferida na VPS antes de liberar o acesso público.

A validação local incluiu 57 testes do backend, 35 testes de dados/permissões e construção das três imagens. Em Compose descartável, executamos as migrations Alembic/Django com contas separadas, a carga simulada usando a conta do coletor e a criação de usuário Django com a conta de aplicação. Testes HTTP via Nginx confirmaram SPA, assets, API paginada com links HTTPS, erro 404 JSON, admin/CSS, redirecionamento HTTPS e autenticação JWT. Não foram feitas chamadas externas de coleta nessa validação. Nenhuma credencial real, alteração de DNS, configuração remota do Dokploy ou implantação na VPS foi executada.

## Limitações e próximos passos

O modelo possui **19 tabelas e 27 relacionamentos** nesta revisão. Além da validação do JSON, o esquema SQLAlchemy e a migration inicial foram executados e testados em PostgreSQL 16 temporário. O coletor manual também foi testado com respostas simuladas e dados reais; as políticas da carga histórica precisam ser ampliadas para além desse escopo.

Permanecem pendentes:

- Amostras preenchidas de `efeitosRegistrados` e eventual normalização para consulta.
- Confirmação de fuso de origem por campo/período; enquanto ausente, manter somente o original e o instante nulo.
- Evidência de estabilidade das chaves operacionais e tratamento de exceções reais.
- Ampliar a evidência dos critérios de assinatura, completude e reconciliação já implementados na amostra para o recorte histórico.
- Ampliar os adaptadores mantendo a auditoria, a seleção transacional das respostas e a consistência cruzada já implementadas na amostra.
- Ampliar coordenação e recuperação para os futuros recursos de descoberta; o modo amostra já usa bloqueio global de escrita e retomada explícita. Não generalizar a política de `ativo` para todas as tabelas.
- Implementação dos caminhos de descoberta, adaptadores de paginação e validação de cobertura aprovados em 6.3.
- Implementar cadências e janelas históricas sem lacunas; ritmo, timeouts, heartbeat, espera e limites já foram exercitados na amostra.
- Migrations futuras, revisão contínua da delimitação de tabelas administradas por cada ferramenta, models não gerenciados e permissões de leitura da integração Django aprovada no ponto 7. A migration inicial Alembic já está implementada e validada localmente.
- Subitem 8.3 explicitamente adiado: política de backups, retenção dos corpos e monitoramento; proposta preservada como referência, sem aprovação de parâmetros ou alteração estrutural do JSON.
- Mapeamento detalhado das situações legislativas e implantação/validação na VPS, correspondentes à implementação e ao subitem 8.4.

O subitem **8.3 — backups, retenção e monitoramento está adiado** por decisão do responsável. **O esquema, a migration inicial e o coletor manual da primeira amostra estão implementados e validados localmente.** O próximo foco é aplicar a configuração preparada na VPS, conferir portas/permissões e disponibilizar o acesso necessário ao grupo. Contas individuais e encaminhamento em loopback continuam pendentes; contas/schema Django foram preparados na ampliação da seção 20, ainda sem aplicação remota. O subitem 8.4 tem preparação local de dados/backend/frontend concluída e validação remota pendente; versão exata do Ubuntu e versão final do Dokploy serão verificadas na implantação. As decisões dos pontos 1 a 7 e de 8.1/8.2 permanecem registradas; agendamento e descoberta histórica completa continuam pendentes; bloqueios e retomada já existem para a amostra.
