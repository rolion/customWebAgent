"""La recuperación trae las páginas donde está la respuesta."""

import pytest

from tests.eval.checks import check_at_least, chunk_hit

pytestmark = pytest.mark.eval


def test_la_pagina_esperada_esta_en_el_top_k(answers):
    check_at_least(
        {
            name: chunk_hit(a.question.source, [(c.file, c.page) for c in a.chunks])
            for name, a in answers.items()
            if a.question.source
        }
    )
