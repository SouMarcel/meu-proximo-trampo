"""A lixeira do cartão (spec 066): a vaga sai de todo lugar e fica só o que impede a busca de trazê-la de novo."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_limpeza import Base, banco, gravar, vaga  # noqa: E402
import analise  # noqa: E402
import vagas  # noqa: E402


class TestDescartar(Base):
    def test_fica_so_o_que_reconhece_a_vaga(self):
        gravar(vaga("a", etapa="aplicada", triagem="seguir", anotacao="ligar", aderencia=80, kit={"x": 1}),
               vaga("m", origem="manual", url="https://exemplo.invalid/vaga/9", etapa="salva", triagem="seguir"))
        for vid in ("a", "m"):
            banco.descartar(vid)
            v = banco.obter(vid)
            self.assertTrue(banco.arquivada(v))
            self.assertLessEqual(set(v), banco.FICHA_DESCARTE | {"id", "arquivada_em", "triagem"})

    def test_a_busca_nao_traz_de_novo(self):
        gravar(vaga("m", origem="manual", titulo="Analista Alfa", empresa="Empresa Beta",
                    url="https://exemplo.invalid/vaga/9", encontrada_em=banco.hoje()))
        banco.descartar("m")
        indice = banco.IndiceVistas()
        self.assertEqual(indice.achar({"id": "outro", "titulo": "Analista Alfa", "empresa": "Empresa Beta",
                                       "plataforma": "LinkedIn"}), "m")
        self.assertEqual(indice.achar({"id": "m"}), "m")

    def test_leitura_e_analise_em_andamento_nao_regravam(self):
        gravar(vaga("a", descricao=""))
        banco.descartar("a")
        antes = banco.obter("a")
        banco.completar_descricao("a", "Texto que chegou tarde.")
        ok, _ = banco.aplicar_analises([{"id": "a", "aderencia": 90}])
        with mock.patch.dict(vagas.FONTES):
            self.assertEqual(vagas.descrever_uma("a", clique=True)["motivo"], "sem_vaga")
        self.assertIsNone(analise.Fila()._preparar("a"))
        self.assertEqual((ok, banco.obter("a")), ([], antes))

    def test_vaga_que_nao_existe(self):
        with self.assertRaises(KeyError):
            banco.descartar("nao-existe")


if __name__ == "__main__":
    unittest.main()
