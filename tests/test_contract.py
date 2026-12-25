from contract_tester.contract import (
    Contract,
    Interaction,
    TypeMatcher,
    EachLikeMatcher,
    verify_interaction,
)


def test_matching_response_produces_no_mismatches():
    interaction = Interaction(
        description="busca usuario por id",
        request_method="GET",
        request_path="/usuarios/42",
        response_status=200,
        response_shape={"id": TypeMatcher(int), "nome": TypeMatcher(str)},
    )
    mismatches = verify_interaction(interaction, actual_status=200, actual_body={"id": 42, "nome": "Lucas"})
    assert mismatches == []


def test_wrong_status_code_is_a_mismatch():
    interaction = Interaction(
        description="busca usuario por id",
        request_method="GET",
        request_path="/usuarios/42",
        response_status=200,
        response_shape={"id": TypeMatcher(int)},
    )
    mismatches = verify_interaction(interaction, actual_status=404, actual_body={"id": 42})
    assert any(m.path == "status" for m in mismatches)


def test_wrong_field_type_is_a_mismatch():
    interaction = Interaction(
        description="busca usuario",
        request_method="GET",
        request_path="/usuarios/42",
        response_status=200,
        response_shape={"id": TypeMatcher(int)},
    )
    mismatches = verify_interaction(interaction, actual_status=200, actual_body={"id": "nao-e-um-numero"})
    assert any(m.path == "id" for m in mismatches)


def test_missing_required_field_is_a_mismatch():
    interaction = Interaction(
        description="busca usuario",
        request_method="GET",
        request_path="/usuarios/42",
        response_status=200,
        response_shape={"id": TypeMatcher(int), "email": TypeMatcher(str)},
    )
    mismatches = verify_interaction(interaction, actual_status=200, actual_body={"id": 42})
    assert any(m.path == "email" for m in mismatches)


def test_extra_fields_in_actual_response_are_not_mismatches():
    interaction = Interaction(
        description="busca usuario",
        request_method="GET",
        request_path="/usuarios/42",
        response_status=200,
        response_shape={"id": TypeMatcher(int)},
    )
    mismatches = verify_interaction(
        interaction, actual_status=200, actual_body={"id": 42, "campo_novo_do_provedor": "valor"}
    )
    assert mismatches == []  # contrato nao fixa TODOS os campos, so os que o consumidor usa


def test_nested_object_shape_is_verified_recursively():
    interaction = Interaction(
        description="busca pedido",
        request_method="GET",
        request_path="/pedidos/1",
        response_status=200,
        response_shape={"id": TypeMatcher(int), "endereco": {"cidade": TypeMatcher(str)}},
    )
    mismatches = verify_interaction(
        interaction, actual_status=200, actual_body={"id": 1, "endereco": {"cidade": "SP"}}
    )
    assert mismatches == []


def test_each_like_matcher_validates_every_item_in_a_list():
    interaction = Interaction(
        description="lista pedidos",
        request_method="GET",
        request_path="/pedidos",
        response_status=200,
        response_shape={"pedidos": EachLikeMatcher({"id": TypeMatcher(int)})},
    )
    mismatches = verify_interaction(
        interaction,
        actual_status=200,
        actual_body={"pedidos": [{"id": 1}, {"id": 2}, {"id": "invalido"}]},
    )
    assert any("pedidos[2]" in m.path for m in mismatches)


def test_literal_value_in_contract_requires_exact_match():
    interaction = Interaction(
        description="verifica versao da api",
        request_method="GET",
        request_path="/status",
        response_status=200,
        response_shape={"versao_api": "v2"},
    )
    mismatches = verify_interaction(interaction, actual_status=200, actual_body={"versao_api": "v1"})
    assert any(m.path == "versao_api" for m in mismatches)


def test_contract_tracks_multiple_interactions():
    contract = Contract(consumer_name="app-web", provider_name="api-usuarios")
    contract.add_interaction(
        Interaction("busca usuario", "GET", "/usuarios/1", 200, {"id": TypeMatcher(int)})
    )
    contract.add_interaction(
        Interaction("cria usuario", "POST", "/usuarios", 201, {"id": TypeMatcher(int)})
    )
    assert len(contract.interactions) == 2


def test_actual_body_not_a_dict_when_shape_expects_object_is_a_mismatch():
    interaction = Interaction(
        description="busca usuario",
        request_method="GET",
        request_path="/usuarios/1",
        response_status=200,
        response_shape={"id": TypeMatcher(int)},
    )
    mismatches = verify_interaction(interaction, actual_status=200, actual_body="nao-e-um-objeto")
    assert len(mismatches) == 1
    assert "objeto" in mismatches[0].reason
