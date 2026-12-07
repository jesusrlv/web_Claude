# Guía para redactar el análisis

El objetivo es que el creador termine de leer el informe sabiendo **qué repetir, qué dejar de hacer y qué probar** en sus próximos vídeos. Todo lo demás está al servicio de eso.

## Contenido

1. Cómo leer cada métrica
2. Referencias orientativas
3. Qué es un buen hallazgo
4. Cómo construir cada sección
5. Prudencia estadística
6. Errores que hay que evitar

## 1. Cómo leer cada métrica de `metricas.json`

- **`vistas_dia`**: vistas totales divididas entre los días desde la publicación. Es la mejor métrica para comparar vídeos de distinta antigüedad, aunque tiene sesgo: un vídeo de 3 días suele tener más vistas/día que uno de 60, porque las vistas se concentran al principio. Si la antigüedad de los vídeos varía mucho, tenlo en cuenta (mira `correlaciones.edad_vs_vistas` y la `edad_dias` de cada vídeo).
- **`vistas`**: favorecen a los vídeos antiguos. Úsalas para hablar de alcance acumulado, no para decidir qué funciona mejor.
- **`indice_vs_mediana`**: 2,0 significa el doble de vistas/día que el vídeo típico del periodo. Es la forma más clara de comunicar un caso excepcional.
- **`engagement_pct`**: (me gusta + comentarios) / vistas. Mide cuánto conecta el vídeo con quien lo ve, no cuánta gente lo ve. Un vídeo con muchas vistas y engagement bajo probablemente llegó a público nuevo (eso es bueno para crecer); uno con pocas vistas y engagement alto gustó mucho a la audiencia fiel, pero no se distribuyó: suele ser un problema de título o miniatura, o un tema de nicho.
- **`comentarios_por_mil`**: indica si el vídeo genera conversación. Las preguntas a la audiencia y los temas polémicos o útiles lo hacen subir.
- **`tendencias.*`**: comparan la mediana de la mitad antigua con la de la mitad reciente. La `lectura` ya aplica un umbral de ±15 %. `pendiente_por_video_pct` es la misma idea calculada con regresión lineal, útil para confirmar la dirección. Si hay formatos mezclados, existe además `tendencias_solo_videos_largos`. Un Short viral o un directo pueden inflar o hundir la tendencia general, así que basa la conclusión sobre la evolución del canal en la de vídeos largos y menciona el Short o el directo por separado.
- **`resumen.concentracion_top1_pct`**: si un solo vídeo acapara más del 40-50 % de las vistas del periodo, la media está distorsionada; habla de medianas y analiza ese vídeo aparte.
- **`resumen.vistas_mediana_por_suscriptor`**: muy por debajo de 0,1 suele indicar que los suscriptores no ven los vídeos nuevos (audiencia desconectada o suscriptores antiguos inactivos).
- **`por_formato`, `por_dia_semana`, `por_franja_horaria`, `por_tramo_duracion`**: fíjate siempre en el número de vídeos de cada grupo. Un grupo con 1 vídeo es una anécdota, no un patrón.
- **`titulos`**: compara la mitad que más vistas/día obtiene con la que menos. Las diferencias en palabras frecuentes, números o preguntas dan pistas sobre qué temas y enfoques atraen. Formúlalas como hipótesis para probar.
- **`metadatos`**: descripciones cortas, sin etiquetas, sin subtítulos o sin enlaces son mejoras rápidas y baratas. Son buenos candidatos a "puntos a mejorar" de prioridad media, pero no los presentes como la causa principal de un mal rendimiento, porque su impacto real es modesto.
- **`correlaciones`**: valores de -1 a 1. Con menos de 10 vídeos son muy inestables; menciónalas solo si son fuertes (|r| > 0,6) y siempre como indicio.

## 2. Referencias orientativas

Úsalas solo para dar contexto y dilo así ("como referencia general..."). Varían mucho según el nicho y el tamaño del canal, y la comparación más fiable siempre es el canal consigo mismo.

- Engagement (me gusta + comentarios) / vistas en vídeos largos: alrededor del 2-6 % es habitual; más del 8 % es muy alto. En los Shorts suele ser distinto, así que no los mezcles.
- Comentarios por cada mil vistas: 1-5 es habitual.
- Constancia: una cadencia estable (por ejemplo, semanal) suele importar más que la frecuencia absoluta. Los huecos largos (`dias_entre_publicaciones_max`) pueden enfriar a la audiencia.

## 3. Qué es un buen hallazgo

Un buen hallazgo es **específico, se apoya en datos y tiene consecuencias**:

> **Los tutoriales paso a paso multiplican tu alcance.** Los dos vídeos con formato tutorial (V3 y V5) son los únicos por encima de 2 veces la mediana de vistas/día, y sus títulos empiezan por "Cómo". Merece la pena convertirlo en una serie.
> *Dato: V3 2,6×, V5 2,1×; resto entre 0,5× y 1,2×.*

Frente a uno de relleno:

> ~~Publicar con constancia es importante para el algoritmo.~~ (Sirve para cualquier canal, no cita ningún dato y no dice qué hacer).

Pregúntate: *¿podría aparecer esta frase en el informe de cualquier otro canal?* Si la respuesta es sí, reescríbela con los datos de este canal o elimínala.

## 4. Cómo construir cada sección

- **Resumen ejecutivo**: en el primer párrafo, la foto general (cuántos vídeos, rendimiento típico, tendencia). En el segundo, lo más importante que se ha descubierto. En el tercero, la primera acción. Alguien que solo lea esto debe quedarse con lo esencial.
- **Tendencias**: la dirección de las vistas/día y del engagement, la evolución de la cadencia de publicación y, si los hay, los cambios de formato o de duración. Explica las posibles causas observables (por ejemplo, "coincide con el paso a vídeos de más de 15 minutos").
- **Hallazgos**: patrones y casos extremos. Qué tienen en común los mejores vídeos y qué los peores. Describe los vídeos atípicos y lo que los distingue.
- **Oportunidades**: lo que ya funciona y se puede amplificar (temas que convierten, formatos infrautilizados que rindieron bien, días u horas con mejor respuesta, vídeos de alto engagement con poco alcance a los que les vendría bien un nuevo título o miniatura).
- **Puntos a mejorar**: lo que frena al canal, dicho con tacto pero con claridad. Cada punto debe llevar una dirección de mejora.
- **Recomendaciones**: acciones concretas y comprobables ("Publica 3 tutoriales en las próximas 4 semanas y compara sus vistas/día con la mediana actual de X"). `prioridad` alta = mayor impacto esperado y bajo esfuerzo. El `plazo` puede ser "esta semana", "próximo mes", etc.
- **Ideas de contenido**: derivadas de los temas y formatos ganadores, con un título tentativo.
- **Limitaciones**: solo las propias de este caso (por ejemplo, "V6 se publicó hace 2 días"). Las genéricas ya las añade el PDF.

## 5. Prudencia estadística

- Con menos de 5 vídeos, no hables de "tendencias": habla de "lo que se observa en estos vídeos" y recomienda repetir el análisis con más vídeos.
- Correlación no es causalidad. Usa "coincide con", "sugiere" o "merece la pena probar".
- La API pública no da CTR, retención ni fuentes de tráfico. No inventes esas cifras. Si un diagnóstico depende de ellas (por ejemplo, "el título no atrae clics"), preséntalo como hipótesis y sugiere comprobarlo en YouTube Studio.

## 6. Errores que hay que evitar

- Repetir en el texto todas las cifras de las tablas. El PDF ya las muestra; el texto debe interpretarlas.
- Recomendaciones genéricas ("mejora tus miniaturas") sin vincularlas a un vídeo o dato concreto.
- Un tono alarmista o adulador. Sé honesto: si el canal va bien, dilo; si va mal, dilo con respeto y con un camino a seguir.
- Mezclar Shorts y vídeos largos en la misma comparación sin advertirlo.
