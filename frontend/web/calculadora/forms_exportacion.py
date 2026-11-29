"""Opciones de «Exportar PDF»: lo esencial a la vista; autoría, diseño, papel y partes en «Más opciones»."""

from django import forms

from .exportacion.modelo import COMPLETO, ESENCIAL, RESPUESTAS, Opciones

NIVELES = ((COMPLETO, "Completo"), (ESENCIAL, "Esencial"), (RESPUESTAS, "Respuestas"))
DESCRIPCIONES = {COMPLETO: "Todo lo que PyGebra guardó: pasos, matrices, tablas y gráficas.",
                 ESENCIAL: "Planteamiento, operaciones, primeras y últimas iteraciones y resultado.",
                 RESPUESTAS: "Planteamiento y resultado de cada ejercicio."}


class ExportarForm(forms.Form):
    titulo = forms.CharField(label="Título", max_length=160, required=False, strip=True,
                             widget=forms.TextInput(attrs={"class": "field-input", "autocomplete": "off"}))
    nivel = forms.ChoiceField(label="Detalle", choices=NIVELES, initial=COMPLETO, widget=forms.RadioSelect)
    autor = forms.CharField(label="Autor", max_length=120, required=False, strip=True,
                            widget=forms.TextInput(attrs={"class": "field-input", "autocomplete": "off"}))
    institucion = forms.CharField(label="Institución o curso", max_length=160, required=False, strip=True,
                                  widget=forms.TextInput(attrs={"class": "field-input", "autocomplete": "off"}))
    diseno = forms.ChoiceField(label="Diseño", choices=(("editorial", "Editorial"), ("compacto", "Compacto")),
                               initial="editorial", widget=forms.RadioSelect)
    papel = forms.ChoiceField(label="Papel", choices=(("carta", "Carta"), ("a4", "A4")), initial="carta",
                              widget=forms.RadioSelect)
    portada = forms.BooleanField(label="Portada", required=False, initial=True)
    indice = forms.BooleanField(label="Índice", required=False, initial=True)
    graficas = forms.BooleanField(label="Gráficas", required=False, initial=True)
    # Una casilla desmarcada no viaja: este marcador distingue «sin portada» de «aún sin opciones».
    definidas = forms.BooleanField(required=False, widget=forms.HiddenInput)

    def opciones(self, titulo_por_defecto, fecha):
        datos = self.cleaned_data
        return Opciones(titulo=datos["titulo"] or titulo_por_defecto, autor=datos["autor"], institucion=datos["institucion"],
                        nivel=datos["nivel"], diseno=datos["diseno"], papel=datos["papel"], portada=datos["portada"],
                        indice=datos["indice"], graficas=datos["graficas"], fecha=fecha)


def datos_iniciales(alcance, titulo, recordadas):
    """Lo que la página propone: el título del alcance; una resolución suelta, sin portada ni índice."""
    suelta = alcance != "proyecto"
    return {"titulo": titulo, "nivel": COMPLETO, "diseno": "editorial", "papel": "carta", "portada": not suelta,
            "indice": not suelta, "graficas": True, "definidas": True, **recordadas}
