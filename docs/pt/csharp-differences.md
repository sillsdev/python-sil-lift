# Diferenças em relação às bibliotecas C# {#differences-from-the-c-libraries}

O sil-lift é, de certa forma, análogo às ferramentas LIFT da SIL para C#, consistindo principalmente em duas partes da [libpalaso](https://github.com/sillsdev/libpalaso):

- `SIL.Lift`: analisador, validador, migrador, `LiftSorter`.
- `SIL.DictionaryServices`: o modelo `LexEntry`/`LexSense`, com o seu próprio leitor/gravador LIFT, utilizado pelo The Combine e pelo WeSay.

O sil-lift é uma implementação nova, não uma adaptação. Esta página resume os casos em que o comportamento difere deliberadamente.

## Âmbito {#scope}

| Capacidade         | Bibliotecas C#                                                                    | sil-lift                                                                                  |
| ------------------ | --------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Versões do LIFT    | 0.10–0.13 (migração integrada) | **Apenas 0.13**; as versões mais antigas são rejeitadas com um erro claro |
| Migração de versão | `Migrator` (cadeia XSLT)                                       | nenhuma; utilize os XSLTs do «lift-standard» para atualizações pontuais                   |
| Validação          | Apenas RELAX NG (`Validator`)                                  | RELAX NG + verificações de esquema e semânticas                                           |
| Streaming          | análise sintática com granularidade interna das entradas                          | API pública `open_reader` / `open_writer`                                                 |

## Formato da API {#api-shape}

O analisador do `SIL.Lift` é orientado por callbacks (`ILexiconMerger`): envia eventos de análise a um consumidor. Em vez disso, o sil-lift devolve um gráfico de objetos simples (classes de dados tipadas para cada elemento LIFT), porque os programadores de Python preferem objetos, e não callbacks.

O `SIL.DictionaryServices` sobrepõe um modelo de objetos `LexEntry`/`LexSense` ao `SIL.Lift`, mas trata-se de um modelo de aplicação: representa apenas as estruturas que essas aplicações utilizam. A resserialização através deste método não consegue, portanto, preservar o conteúdo fora do modelo da mesma forma que o tratamento de resíduos LIFT e a fidelidade de bytes do sil-lift o fazem (ver abaixo).

A API de streaming devolve o _mesmo_ tipo `Entry`, pelo que não há um segundo modelo simplificado para aprender.

## Fidelidade de ida e volta {#round-trip-fidelity}

A diferença deliberada mais marcante. Ao guardar com o `SIL.Lift`, todo o documento é novamente serializado. A sil-lift garante:

- um documento inalterado é guardado com **identidade de bytes**, e
- As entradas que não são alteradas mantêm os seus bytes de origem exatos, mesmo quando outras entradas são alteradas: divisão em blocos de bytes por entrada, aplicada automaticamente.

Consulte [Garantias de fidelidade](fidelity.md).

## Validação {#validation}

O `Validator` do C# executa uma passagem RELAX NG e apresenta os primeiros erros sob a forma de cadeias de caracteres. O sil-lift apresenta um fluxo estruturado de `Problem`, cada um dos quais contém o ficheiro, a entrada e a linha a que se refere. A sua camada de esquema diverge deliberadamente em três pontos:

- **Os URIs inválidos são avisos, não erros.** O motor RELAX NG do C# nunca impôs o tipo de dados `anyURI`, pelo que o FieldWorks (FLEx) tem vindo a inserir hrefs do tipo `file://C:/...` em léxicos reais há anos. A rejeição desses ficheiros faria com que praticamente todas as exportações do FLEx fossem sinalizadas.
- **As regras do Schematron são aplicadas** (como verificações semânticas): as formas duplicadas e as co-restrições semelhantes na gramática LIFT foram ignoradas silenciosamente pela validação em C#.
- **As comparações de identificadores de intervalo são normalizadas segundo o Unicode** (NFC), uma vez que as exportações do FLEx misturam identificadores NFC e NFD. As referências que só são resolvidas após a normalização são indicadas como avisos de `normalization-mismatch`, uma verificação que não tem equivalente em C#. Consulte [Resultados do FieldWorks (FLEx) em condições reais](guides/validate.md#real-world-fieldworks-flex-output).

Quando o sil-lift valida um `.lift`, também valida os componentes `.lift-ranges` em relação a um esquema para documentos de intervalos autónomos, fornecido pelo `lift-standard`. O `Validator` do C# não verifica ficheiros `.lift-ranges`.

## Ordenação canónica {#canonical-sorting}

O `Lexicon.sort()` reflete as regras fundamentais do `LiftSorter` (entradas por GUID, sem distinção entre maiúsculas e minúsculas; intervalos e elementos de intervalo por ID; definições de campos de cabeçalho por etiqueta; significados mantidos na ordem do ficheiro; espaços em branco dentro de `<text>` nunca são alterados), com três diferenças:

- as entradas sem um GUID são ordenadas de forma determinística por ID (o `LiftSorter` pressupõe a existência de um GUID);
- a ordenação é independente da configuração regional (pontos de código com maiúsculas e minúsculas ignoradas, e não a ordenação de cultura invariante do .NET);
- As listas do mesmo tipo, como notas, relações e formulários, mantêm a ordem do documento em vez de serem reordenadas por chave; o agrupamento já é determinístico e reordená-las apenas acrescenta ruído às diferenças.

O ficheiro `canonicalizeLift.xsl` do repositório de especificações não é utilizado de todo: elimina os espaços em branco no texto lexical (de forma destrutiva) e os identificadores gerados variam em cada execução.

## Não transitado {#not-carried-over}

- Funcionalidades específicas do WeSay (painel de controlo/gestão de configurações relacionadas com ficheiros LIFT).
- `SynchronicMerger` (fusão de ficheiros de atualização do LIFT): a ideia da divisão em blocos de bytes mantém-se na camada de fidelidade, mas a fusão já não.
- Análise do sistema de escrita LDML: os ficheiros na pasta `WritingSystems/` são tratados como conteúdo opaco da pasta.
