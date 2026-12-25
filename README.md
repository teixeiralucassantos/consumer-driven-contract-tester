# Consumer-Driven Contract Tester

Biblioteca simplificada de testes de contrato guiados pelo consumidor
(consumer-driven contract testing, no estilo do Pact): o consumidor
define a forma esperada da resposta de uma interacao, e o provedor
verifica suas respostas reais contra esse contrato — sem exigir testes
de integracao completos entre os dois servicos.

## Funcionalidades

- `Interaction`: descreve uma interacao esperada (metodo, path, status
  de resposta e a FORMA esperada do corpo da resposta).
- `TypeMatcher(tipo)`: casa qualquer valor do tipo informado (ex:
  `TypeMatcher(int)`), em vez de exigir um valor exato — o contrato fixa
  a forma dos dados, nao o conteudo especifico, que muda a cada
  chamada real.
- `EachLikeMatcher(formato_do_item)`: casa uma lista de tamanho
  variavel onde cada elemento deve seguir o formato informado.
- `verify_interaction(interacao, status_real, corpo_real)`: compara a
  resposta real do provedor contra o contrato, retornando uma lista de
  `Mismatch` (divergencias) — vazia se tudo bate.
- `Contract`: agrupa varias interacoes entre um consumidor e um
  provedor especificos.

## Problema resolvido

Quando o servico A (consumidor) depende da API do servico B (provedor),
testar a integracao entre eles de ponta a ponta exige subir os dois
servicos juntos — lento e fragil em pipelines de CI. Testes de contrato
guiados pelo consumidor resolvem isso separando a verificacao em duas
pontas independentes: o consumidor registra um contrato dizendo
exatamente quais campos ele usa da resposta do provedor (e de que tipo),
e o provedor roda esse contrato no seu PROPRIO pipeline de CI contra
suas respostas reais — sem precisar subir o consumidor. Uma mudanca no
provedor que quebraria o consumidor (ex: removeu um campo que o
consumidor usa, ou mudou seu tipo) e detectada no CI do provedor, antes
do deploy, sem a lentidao de um teste de integracao completo.

## Arquitetura

- `src/contract_tester/contract.py` — `verify_interaction` delega a
  `_match_shape`, que percorre recursivamente objetos, listas e
  matchers (`TypeMatcher`, `EachLikeMatcher`) comparando a forma
  esperada contra o valor real, sem exigir correspondencia exata de
  campos extras que o contrato nao mencionou.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from contract_tester.contract import Interaction, TypeMatcher, EachLikeMatcher, verify_interaction

interacao = Interaction(
    description="lista pedidos do usuario",
    request_method="GET",
    request_path="/usuarios/42/pedidos",
    response_status=200,
    response_shape={"pedidos": EachLikeMatcher({"id": TypeMatcher(int), "total": TypeMatcher(float)})},
)

# no pipeline de CI do provedor, contra uma resposta real:
divergencias = verify_interaction(interacao, actual_status=resposta.status_code, actual_body=resposta.json())
assert not divergencias, divergencias
```

## Testes

```powershell
pytest -v
```

10 testes cobrindo resposta conforme o contrato, status incorreto, tipo
de campo incorreto, campo obrigatorio ausente, campos extras ignorados,
objetos aninhados, listas de tamanho variavel com `EachLikeMatcher`,
valores literais exigindo igualdade exata, multiplas interacoes em um
contrato e corpo de resposta com tipo totalmente diferente do esperado.

## Limitacoes conhecidas

- Nao inclui um broker de contratos (publicacao/descoberta de
  contratos entre times) nem verificacao do lado do consumidor (mocka a
  resposta do provedor para testar o proprio consumidor); cobre apenas
  a verificacao do lado do provedor.
- Matchers limitados a tipo exato e listas homogeneas; nao implementa
  matchers de regex ou de intervalo numerico como o Pact completo.

## Licenca

MIT
