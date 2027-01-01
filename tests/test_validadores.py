"""Testes CPU-only dos validadores determinísticos BR (rodam em CI sem GPU)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from validadores import cpf_valido, cnpj_valido, gerar_cpf_valido, gerar_cnpj_valido, encontrar_pii_regex


def test_cpf_valido_aceita_gerado():
    for _ in range(50):
        cpf = gerar_cpf_valido()
        assert cpf_valido(cpf), cpf


def test_cpf_rejeita_digito_errado():
    cpf = gerar_cpf_valido()
    digs = list(cpf)
    digs[-1] = str((int(digs[-1]) + 1) % 10)
    assert not cpf_valido("".join(digs))


def test_cpf_rejeita_todos_iguais():
    assert not cpf_valido("111.111.111-11")
    assert not cpf_valido("00000000000")


def test_cnpj_valido_aceita_gerado():
    for _ in range(50):
        cnpj = gerar_cnpj_valido()
        assert cnpj_valido(cnpj), cnpj


def test_cnpj_rejeita_digito_errado():
    cnpj = gerar_cnpj_valido()
    digs = list(cnpj)
    digs[-1] = str((int(digs[-1]) + 1) % 10)
    assert not cnpj_valido("".join(digs))


def test_regexSó_cpf_com_digito_valido():
    texto = f"CPF bom {gerar_cpf_valido()} e CPF ruim 123.456.789-00"
    achados = [r["valor"] for r in encontrar_pii_regex(texto) if r["tipo"] == "cpf"]
    assert len(achados) == 1 and achados[0] != "123.456.789-00"


def test_regex_telefone_email_cep():
    texto = "tel (11) 99999-0000 email teste@email.com cep 01310-100"
    tipos = {r["tipo"] for r in encontrar_pii_regex(texto)}
    assert {"telefone", "email", "cep"} <= tipos


def test_linha_digitavel_boleto():
    from validadores import gerar_linha_digitavel, linha_digitavel_valida
    ld = gerar_linha_digitavel(15000)
    assert len(ld) == 47 and linha_digitavel_valida(ld)
    digs = list(ld)
    digs[5] = str((int(digs[5]) + 1) % 10)
    assert not linha_digitavel_valida("".join(digs))
    assert not linha_digitavel_valida("123")
