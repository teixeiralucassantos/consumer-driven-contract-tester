from dataclasses import dataclass, field
from typing import Any, List


@dataclass
class Mismatch:
    path: str
    reason: str


class TypeMatcher:
    """Casa qualquer valor do tipo Python informado, no estilo do
    matcher 'Like' do Pact: o contrato fixa a FORMA esperada (tipo de
    cada campo), nao o valor exato, permitindo que o provedor retorne
    dados reais (que mudam a cada chamada) sem quebrar o contrato."""

    def __init__(self, expected_type: type):
        self.expected_type = expected_type

    def matches(self, value: Any) -> bool:
        return isinstance(value, self.expected_type)

    def __repr__(self) -> str:
        return f"TypeMatcher({self.expected_type.__name__})"


class EachLikeMatcher:
    """Casa uma lista onde CADA elemento deve corresponder ao formato de
    `item_shape` -- o equivalente ao matcher 'EachLike' do Pact, para
    descrever listas de tamanho variavel sem fixar quantos itens o
    provedor deve retornar."""

    def __init__(self, item_shape: Any):
        self.item_shape = item_shape


@dataclass
class Interaction:
    description: str
    request_method: str
    request_path: str
    response_status: int
    response_shape: dict = field(default_factory=dict)


@dataclass
class Contract:
    consumer_name: str
    provider_name: str
    interactions: List[Interaction] = field(default_factory=list)

    def add_interaction(self, interaction: Interaction) -> None:
        self.interactions.append(interaction)


def _match_shape(expected: Any, actual: Any, path: str, mismatches: List[Mismatch]) -> None:
    if isinstance(expected, TypeMatcher):
        if not expected.matches(actual):
            mismatches.append(
                Mismatch(path=path, reason=f"esperava tipo '{expected.expected_type.__name__}', recebeu '{type(actual).__name__}'")
            )
        return

    if isinstance(expected, EachLikeMatcher):
        if not isinstance(actual, list):
            mismatches.append(Mismatch(path=path, reason=f"esperava uma lista, recebeu '{type(actual).__name__}'"))
            return
        for index, item in enumerate(actual):
            _match_shape(expected.item_shape, item, f"{path}[{index}]", mismatches)
        return

    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            mismatches.append(Mismatch(path=path, reason=f"esperava um objeto, recebeu '{type(actual).__name__}'"))
            return
        for key, expected_value in expected.items():
            field_path = f"{path}.{key}" if path else key
            if key not in actual:
                mismatches.append(Mismatch(path=field_path, reason="campo obrigatorio ausente na resposta do provedor"))
                continue
            _match_shape(expected_value, actual[key], field_path, mismatches)
        return

    if isinstance(expected, list):
        if not isinstance(actual, list):
            mismatches.append(Mismatch(path=path, reason=f"esperava uma lista, recebeu '{type(actual).__name__}'"))
            return
        for index, (expected_item, actual_item) in enumerate(zip(expected, actual)):
            _match_shape(expected_item, actual_item, f"{path}[{index}]", mismatches)
        return

    # valor literal: exige igualdade exata (ex: um status/codigo fixo no contrato)
    if expected != actual:
        mismatches.append(Mismatch(path=path, reason=f"esperava valor exato '{expected!r}', recebeu '{actual!r}'"))


def verify_interaction(interaction: Interaction, actual_status: int, actual_body: dict) -> List[Mismatch]:
    """Verifica se uma resposta REAL do provedor satisfaz o contrato
    definido pelo consumidor para esta interacao -- testes de contrato
    guiados pelo consumidor (consumer-driven contract testing, como o
    Pact) rodam esta verificacao no pipeline de CI do PROVEDOR, usando
    contratos publicados pelos consumidores, para detectar uma mudanca
    que quebraria algum consumidor ANTES do deploy, sem que o provedor
    precise rodar os testes de integracao completos de cada consumidor."""
    mismatches: List[Mismatch] = []

    if actual_status != interaction.response_status:
        mismatches.append(
            Mismatch(path="status", reason=f"esperava status {interaction.response_status}, recebeu {actual_status}")
        )

    _match_shape(interaction.response_shape, actual_body, "", mismatches)
    return mismatches
