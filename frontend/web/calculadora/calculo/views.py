"""Vistas de Cálculo y estados que pueden pasar al cuaderno."""

from django.template.response import TemplateResponse
from django.views.decorators.http import require_http_methods

from backend.calculo.ejecucion import calcular

from ..teclados import perfiles_para
from .forms import DefinidaForm, DerivadaForm, FuncionForm, LimiteForm


def _resolver(request, formulario, modo):
    post = request.method == "POST"
    inicial = {k: request.GET[k] for k in formulario.base_fields if k in request.GET}
    form = formulario(request.POST if post else None, initial=inicial)
    resultado = None
    if post and form.is_valid():
        estado, datos = calcular(modo, form.cleaned_data)
        if estado == "resultado":
            resultado = datos
        elif estado == "entrada":
            form.add_error("punto" if "punto" in form.fields else None, datos)
        elif estado == "presupuesto":
            resultado = {"estado": "presupuesto", "titulo": "Presupuesto computacional agotado",
                         "razon": "El cálculo se detuvo. Prueba una expresión más corta o vuelve a intentarlo."}
        else:
            form.add_error(None, "La operación se interrumpió antes de obtener un resultado.")
    return TemplateResponse(request, "calculadora/modules/calculo/index.html", {
        "form": form, "resultado": resultado, "operacion_calculo": modo,
        "resultado_archivable": bool(resultado and resultado["estado"] != "presupuesto"),
        "perfiles_teclado": perfiles_para("funcion-real"),
        "accion_calculo": {"derivada": "Derivar", "limite": "Calcular límite",
                           "primitiva": "Encontrar primitiva", "definida": "Calcular integral"}[modo],
    })


@require_http_methods(["GET", "POST"])
def derivada(request):
    return _resolver(request, DerivadaForm, "derivada")


@require_http_methods(["GET", "POST"])
def limite(request):
    return _resolver(request, LimiteForm, "limite")


@require_http_methods(["GET", "POST"])
def primitiva(request):
    return _resolver(request, FuncionForm, "primitiva")


@require_http_methods(["GET", "POST"])
def definida(request):
    return _resolver(request, DefinidaForm, "definida")
