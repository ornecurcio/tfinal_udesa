<div align="center">

**Universidad de San Andrés**

**Departamento de Matemática y Ciencias**

**Maestría en Ciencia de Datos**

<br>

# Cobertura de reservas, equidad de ingresos y mentoría: un modelo de asignación de instructores en una escuela de buceo


<br>

**Trabajo final de investigación**

<br>

Alumno/a: Curcio, Ornela Ivana

Mentor/a: Zabala, Paula

<br>

Febrero de 2027

</div>

---

## Índice

- [Cobertura de reservas, equidad de ingresos y mentoría: un modelo de asignación de instructores en una escuela de buceo](#cobertura-de-reservas-equidad-de-ingresos-y-mentoría-un-modelo-de-asignación-de-instructores-en-una-escuela-de-buceo)
  - [Índice](#índice)
  - [1. Resumen ejecutivo](#1-resumen-ejecutivo)
  - [2. Introducción](#2-introducción)
  - [3. Marco teórico](#3-marco-teórico)
    - [3.1. El problema de asignación de personal](#31-el-problema-de-asignación-de-personal)
    - [3.2. Equidad en la asignación de recursos](#32-equidad-en-la-asignación-de-recursos)
    - [3.3. Optimización con múltiples objetivos](#33-optimización-con-múltiples-objetivos)
    - [3.4. Programación lineal entera y branch and cut](#34-programación-lineal-entera-y-branch-and-cut)
  - [4. El proyecto](#4-el-proyecto)
    - [4.1. La escuela de buceo y su operación](#41-la-escuela-de-buceo-y-su-operación)
    - [4.2. Descripción del modelo](#42-descripción-del-modelo)
      - [4.2.1. Conjuntos y parámetros](#421-conjuntos-y-parámetros)
      - [4.2.2. Variables de decisión](#422-variables-de-decisión)
      - [4.2.3. Restricciones](#423-restricciones)
      - [4.2.4. Función de calidad](#424-función-de-calidad)
    - [4.3. Esquema de resolución](#43-esquema-de-resolución)
    - [4.4. Verificación independiente y encadenamiento de quincenas](#44-verificación-independiente-y-encadenamiento-de-quincenas)
    - [4.5. Justificación de los criterios de calidad](#45-justificación-de-los-criterios-de-calidad)
    - [4.6. Diseño de la evaluación](#46-diseño-de-la-evaluación)
      - [4.6.1. Datos y condiciones de comparación](#461-datos-y-condiciones-de-comparación)
      - [4.6.2. Verificación funcional](#462-verificación-funcional)
      - [4.6.3. Vector de referencia y análisis de sensibilidad](#463-vector-de-referencia-y-análisis-de-sensibilidad)
      - [4.6.4. Indicadores y reglas de comparación](#464-indicadores-y-reglas-de-comparación)
      - [4.6.5. Presupuesto y criterio de selección](#465-presupuesto-y-criterio-de-selección)
      - [4.6.6. Registro y reproducibilidad](#466-registro-y-reproducibilidad)
    - [4.7. Selección de pesos](#47-selección-de-pesos)
      - [4.7.1. Sensibilidad sobre real1 → real2](#471-sensibilidad-sobre-real1--real2)
      - [4.7.2. Estabilidad y elección](#472-estabilidad-y-elección)
    - [4.8. Resultados de la evaluación final de cuatro quincenas](#48-resultados-de-la-evaluación-final-de-cuatro-quincenas)
      - [4.8.1. Cobertura, participación e ingresos nuevos](#481-cobertura-participación-e-ingresos-nuevos)
      - [4.8.2. Evolución de la equidad acumulada](#482-evolución-de-la-equidad-acumulada)
      - [4.8.3. Mentoría, jornadas e integridad de reservas](#483-mentoría-jornadas-e-integridad-de-reservas)
      - [4.8.4. Calidad computacional y alcance de los resultados](#484-calidad-computacional-y-alcance-de-los-resultados)
  - [5. Conclusiones](#5-conclusiones)
    - [5.1. Aportes y conclusiones de la evaluación](#51-aportes-y-conclusiones-de-la-evaluación)
    - [5.2. Potenciales líneas de investigación](#52-potenciales-líneas-de-investigación)
  - [6. Anexos](#6-anexos)
  - [7. Referencias bibliográficas](#7-referencias-bibliográficas)

---

## 1. Resumen ejecutivo

Este trabajo formula la asignación quincenal de instructores de una escuela de buceo de Tailandia mediante programación lineal entera mixta. El modelo integra capacidades por categoría, integridad de reservas, clases compartidas, descansos y compromisos entre períodos. Se implementa en Python con DOcplex y CPLEX y se acompaña de un verificador independiente.

La resolución tiene dos etapas. Primero se maximiza la cantidad de reservas cubiertas por completo y luego, manteniendo esa cobertura, se equilibra el ingreso mínimo, la dispersión, la participación, la mentoría, la fragmentación, las jornadas y la jerarquía salarial. El mínimo y la dispersión utilizan ingresos acumulados; el piso y la jerarquía se evalúan sobre ingresos nuevos. Una meta flexible de tres días de mentoría por Initial orienta el acompañamiento sin impedir intercambios favorables con equidad. La sensibilidad de pesos y la comprobación con tres semillas fundamentan el perfil elegido, con $\rho=0{,}40$, sin identificar un óptimo único.

La evaluación final encadena cuatro períodos de 14 días, del 1 de julio al 25 de agosto de 2026, con 17 instructores. Los importes se expresan en baht tailandés (THB). Cubre 359 de 360 reservas y atiende a 891 de 895 alumnos. Todos los instructores participan en cada período, se satisfacen los pisos de ingresos y no aparecen inversiones salariales Initial–SemiSenior. El menor ingreso acumulado final es 68.200 THB; la suma de rangos dentro de las categorías termina en 1.420, frente a 2.800 tras la primera quincena, con una evolución no monótona. La meta de mentoría se cumple en 15 de 16 observaciones instructor–quincena; el único faltante es de un día.

Con un presupuesto nominal de 30 minutos por quincena, se demuestra cobertura máxima condicionada al estado recibido. Las etapas de calidad terminan por tiempo, con brechas entre 0,698 % y 2,931 %, sin alcanzar la tolerancia del 0,5 %. Las dos demandas adicionales se evalúan con pesos previamente fijados. Los resultados acreditan factibilidad y continuidad en esta secuencia, sin demostrar optimalidad conjunta, superioridad frente al reparto manual ni generalización a otras temporadas.

---

## 2. Introducción

En las escuelas de buceo recreativo, la demanda de cursos es irregular: se concentra en temporadas, fines de semana y feriados dependiendo de la ubicación geográfica de la escuela. Las reservas pueden contratarse con anticipación o el día previo al inicio del curso en muchos casos. Las reservas corresponden a grupos de distinto tamaño, con fechas de inicio y combinaciones de cursos propias. Por otro lado, el plantel de instructores es heterogéneo. No todos pueden atender la misma cantidad de alumnos a la vez, y la experiencia de cada uno condiciona tanto la seguridad de la actividad como la expectativa de ingresos. Cuando la remuneración depende de los alumnos atendidos, la forma en que se reparten las reservas determina directamente cuánto gana cada instructor en la quincena.

En la escuela estudiada, cada instructor cobra un monto por alumno atendido que depende de la ruta contratada. Según la descripción operativa aportada para el estudio, las asignaciones se organizan manualmente y día a día. La propuesta busca explicitar y evaluar conjuntamente cobertura, equidad de ingresos, descansos, continuidad de las progresiones y clases compartidas. Su evaluación no presupone que cualquier reparto manual sea inferior.

Este trabajo propone un modelo de optimización que formaliza el problema quincenal mediante programación lineal entera mixta. Su resolución permite demostrar optimalidad en la etapa de cobertura y obtener soluciones de calidad con brechas de optimalidad controladas o con límite de tiempo.

El enfoque se inscribe en la literatura bajo la asignación de personal (*staff scheduling and rostering*), con dos particularidades del caso estudiado. Primero, la unidad que se asigna no es un turno sino una sesión de enseñanza de varios días, que puede agrupar varias reservas compatibles. Segundo, se prioriza la cobertura de reservas y, manteniendo la cantidad alcanzada, se equilibra la distribución de ingresos con otras preferencias operativas y formativas.

Para el desarrollo se utilizó el lenguaje Python 3.12.10, la biblioteca DOcplex y el solver IBM ILOG CPLEX 22.2.0.0. El código define la lectura y validación de los datos, la construcción del modelo, el esquema de resolución por etapas, un verificador independiente y la generación de los archivos de reporte y de la quincena siguiente.

El documento se organiza de la siguiente manera. La sección 3 presenta los conceptos teóricos en los que se apoya el trabajo. La sección 4 describe la operación de la escuela, el modelo matemático completo, el esquema de resolución, la verificación y la justificación de los criterios de calidad. La sección 4.6 presenta el diseño de la evaluación; la sección 4.7, la sensibilidad y la elección de los pesos, y la sección 4.8, los resultados de la evaluación final de cuatro quincenas. La sección 5 recoge los aportes y las líneas de investigación futuras.

---

## 3. Marco teórico

Este trabajo se apoya en conceptos de optimización combinatoria y programación entera estudiados en la Maestría en Ciencia de Datos de la Universidad de San Andrés, y en la literatura sobre asignación de personal y sobre equidad en problemas de asignación de recursos.

### 3.1. El problema de asignación de personal

Los problemas de *staff scheduling and rostering* consisten en construir cronogramas de trabajo que cubran una demanda de servicio y respeten las reglas laborales, las capacidades del personal y, cuando es posible, sus preferencias. Ernst, Jiang, Krishnamoorthy y Sier (2004, sección 2) organizan estos problemas en módulos: modelado de la demanda, construcción de días libres, de turnos y de jornadas, asignación de tareas y asignación del personal a los cronogramas resultantes. Estos autores también señalan que cada sector de aplicación (transporte, salud, centros de llamadas, servicios) tiene requerimientos propios que obligan a adaptar los modelos generales.

La revisión de Van den Bergh, Beliën, De Bruecker, Demeulemeester y De Boeck (2013) clasifica la literatura según las características del personal, las restricciones, los objetivos y los métodos de solución. Destaca una tendencia creciente a incorporar en los modelos la satisfacción y la equidad entre los trabajadores, además de los costos. El caso más estudiado es la programación de enfermería (*nurse rostering*), cuyo estado del arte revisan Burke, De Causmaecker, Vanden Berghe y Van Landeghem (2004). Allí aparecen elementos comunes con este trabajo: categorías de personal con distintas competencias, descansos mínimos, límites de días consecutivos y criterios de reparto equitativo de la carga.

El problema de la escuela de buceo comparte esa estructura, con diferencias relevantes:

- **La demanda llega como reservas indivisibles en lo comercial.** Una reserva se acepta con todos sus alumnos o no se acepta. En la revisión actual, las reservas de hasta tres alumnos requieren instructor único; las de cuatro admiten Senior(4) o Senior(3)+Initial(1), y las de cinco o más admiten varios instructores de la misma sesión. En una ampliación que incluya embarcaciones, no será admisible separar a los integrantes de una reserva en distintos barcos. Esta restricción logística todavía no está modelada.
- **La unidad de trabajo es una sesión de varios días consecutivos.** Su duración depende de la ruta de cursos contratada, y el instructor que la toma queda ocupado todos esos días.
- **Las reservas compatibles pueden compartir clase.** Así, un instructor atiende alumnos de distintas reservas en una misma jornada, sujeto a su cupo. La aceptación íntegra de una reserva es compatible tanto con asignarle varios instructores como con compartir clase con otras reservas.
- **Algunas progresiones de cursos exigen un día de descanso** al terminar, como regla operativa adoptada para este caso. El límite de seis días consecutivos y el descanso después de OW→AOW o BD→OW→AOW son supuestos explícitos del modelo, no umbrales clínicos derivados de la bibliografía de programación de personal.
- **El horizonte es rodante.** Lo que se decide en una quincena genera trabajo y descansos comprometidos en la siguiente.

La clasificación de Van den Bergh et al. (2013, sección 3) distingue restricciones de cobertura, temporales y de equidad, y permite identificar cuáles son obligatorias y cuáles admiten penalizaciones. Esta distinción es esencial para nuestro modelo: la capacidad, las incompatibilidades, la continuidad, el descanso y la integridad de reservas delimitan los planes admisibles; los premios y las penalizaciones de calidad son los que seleccionan entre los planes posibles. Una preferencia favorable no puede compensar el incumplimiento de una regla obligatoria. Özder, Özcan y Eren (2020) amplían esta perspectiva mediante una revisión sistemática que clasifica problemas, sectores y métodos, sin proponer una única combinación de criterios válida para todas las organizaciones.

Reynolds, Pabel, Ferguson y Naweed (2021) aportan evidencia directamente vinculada con el sector: mediante ocho grupos focales con 42 trabajadores del turismo de arrecifes del norte de Queensland, estudian causas y consecuencias percibidas de la pérdida de sueño y la fatiga. Sus resultados señalan factores individuales, organizacionales y sectoriales, y la necesidad de considerar horarios y descansos en la gestión del personal. Este antecedente fundamenta la relevancia de incluir el descanso en la planificación, pero no valida las duraciones concretas adoptadas en esta tesis ni permite atribuir al modelo una reducción demostrada del riesgo de accidentes.

Borgonjon y Maenhout (2024) integran formación, aprendizaje y pérdida de habilidades en decisiones de dotación de personal. Entre las modalidades de formación consideran el *shadow training*, en el que un trabajador aprende de un compañero con mayor competencia asignado a la misma tarea. Este antecedente permite situar la coasignación Senior–Initial como una oportunidad formativa dentro de la planificación. La presente tesis mantiene capacidades fijas y cuenta días de acompañamiento; no estima adquisición de competencias ni mejora de productividad, y la meta de tres días es una preferencia del caso, no un umbral derivado de ese estudio.

### 3.2. Equidad en la asignación de recursos

Cuando una decisión centralizada afecta el bienestar de varias partes, maximizar la eficiencia total puede producir repartos muy desiguales. Bertsimas, Farias y Trichakis (2011) estudian dos nociones de equidad ampliamente aceptadas, la equidad proporcional y la equidad *max–min*. Definen el **precio de la equidad** como la pérdida relativa de eficiencia del sistema al imponer una asignación equitativa en lugar de una plenamente eficiente.

En esta tesis, las restricciones $E\le C_i+R_i$ permiten representar el menor ingreso acumulado entre los instructores, donde $C_i$ es el saldo anterior y $R_i$ el ingreso nuevo. Sin embargo, $E$ integra una suma ponderada con otras preferencias: el modelo puede aceptar un menor ingreso mínimo si obtiene mejoras suficientes en los otros criterios. Por ello, se incorpora un componente inspirado en el criterio *max–min*, sin afirmar que se obtiene una asignación *max–min* en el sentido completo de Bertsimas et al. (2011). Tampoco se maximiza sucesivamente el menor ingreso, después el segundo menor y así hasta ordenar toda la distribución; este procedimiento sería diferente de las dos etapas implementadas.

La equidad se evalúa en tres dimensiones distintas: el mínimo global protege el menor ingreso acumulado; la dispersión compara saldos acumulados dentro de cada categoría; y el déficit mide la distancia del ingreso nuevo respecto de un piso deseado para la quincena. Ninguna de estas medidas fija por sí sola una diferencia máxima entre categorías. El historial salarial influye en las nuevas decisiones, pero el trabajo heredado no vuelve a generar ingresos. El concepto de precio de la equidad aporta un marco para discutir compensaciones, pero esta tesis no calcula ese precio ni traslada las cotas teóricas del artículo a su región factible discreta.

La dimensión temporal también importa. Lodi, Olivier, Pesant y Sankaranarayanan (2024) estudian equidad en decisiones repetidas con restricciones entre períodos. Van Rossum, Chen y Lodi (2023) analizan la asignación de trabajo a personal homogéneo considerando equidad a lo largo del tiempo. Estos antecedentes fundamentan examinar la distribución más allá de un período aislado. Aquí se incorpora el saldo previo a cada decisión quincenal, con capacidades heterogéneas y compromisos heredados; no se trasladan las garantías de aquellos modelos ni se afirma que resolver quincenas consecutivas optimice conjuntamente toda la trayectoria.

Li, Shehadeh, Curtis y Hochman (2025) incorporan medidas de disparidad a la programación de rotaciones médicas y distinguen la equidad dentro de clases de residentes de la equidad del conjunto. Aunque allí se evalúa la satisfacción de solicitudes de vacaciones y no el ingreso, la distinción ayuda a precisar el alcance de este trabajo: reducir rangos dentro de Senior, SemiSenior e Initial no elimina diferencias entre categorías. La preferencia salarial Initial–SemiSenior es una decisión adicional de la escuela, no una consecuencia matemática de medir dispersión interna.

### 3.3. Optimización con múltiples objetivos

El problema tiene objetivos que compiten entre sí: cubrir reservas, repartir ingresos, ahorrar jornadas, favorecer la mentoría y respetar la jerarquía. En optimización multiobjetivo pueden combinarse mediante prioridades o compensaciones (Ehrgott, 2005); Tartibu (2025) expone la optimalidad de Pareto, el orden lexicográfico y el papel de las preferencias del decisor. En este trabajo se distinguen dos enfoques:

- **Suma ponderada.** Combina los criterios en una única función escalar con pesos que expresan su importancia relativa.
- **Optimización lexicográfica.** Ordena los criterios por prioridad estricta y optimiza cada uno sin empeorar los anteriores.

El modelo combina ambos enfoques: cobertura primero y calidad después. Dentro de la calidad, los términos se ponderan. Los pesos expresan compensaciones entre ingreso mínimo, mentoría y demás preferencias; no existe una etapa exclusiva de ingreso mínimo ni una tercera etapa de desempate.
La cobertura se optimiza primero para evitar que la búsqueda de un reparto más equilibrado deje reservas sin atender cuando existe un plan factible que cubre más. Esta prioridad corresponde a una decisión operativa del caso, no a una exigencia universal de la literatura. Si la primera etapa termina por tiempo sin demostrar optimalidad, la segunda conserva la cobertura encontrada, pero no puede afirmarse que esta sea la máxima posible.

Böðvarsdóttir y Stidsen (2026) revisan métodos multiobjetivo de programación de personal y destacan cómo intervienen las preferencias del decisor. Advierten que una suma ponderada requiere interpretar las escalas y los intercambios entre criterios; los pesos no expresan por sí solos porcentajes de importancia. Esta perspectiva motiva documentar las unidades de la calidad, examinar la sensibilidad y comparar los indicadores operativos, sin presentar un vector como universalmente óptimo.

Gülmez et al. (2026) estudian la programación de personal sanitario con criterios de equilibrio entre trabajo y vida personal, y comparan enfoques evolutivos de suma ponderada y de múltiples objetivos. Su aporte para este trabajo final es mostrar la relevancia de examinar compensaciones entre servicio y condiciones del personal. Aquí se conserva una suma ponderada resuelta con MILP por su correspondencia con la formulación implementada; esta elección no implica enumerar la frontera de Pareto ni demostrar superioridad sobre aquellos métodos.

La alternativa de un único problema con un objetivo jerárquico del tipo $Z = M \cdot N + Q$ requiere elegir una constante $M$ suficientemente grande. Esa elección introduce problemas numéricos conocidos cuando la escala de $Q$ es amplia. Por ese motivo el esquema por etapas es el recomendado, y el modelo único se mantiene como alternativa de comparación (sección 4.3).

Los antecedentes de asignación educativa ayudan a situar el carácter de apoyo a decisiones de la propuesta. Krauss, Lee y Newman (2013, pp. 39–40) modelan la formación de clases a partir de restricciones y preferencias definidas por la administración escolar. Bailey y Michaels (2019) desarrollan un sistema de apoyo basado en programación entera mixta para asignar alumnos a docentes considerando heterogeneidad y equidad. Ongy (2017) formula la asignación de docentes a cursos mediante programación entera mixta y valoraciones de competencia. Estos trabajos respaldan la formalización de criterios educativos y operativos, pero no establecen los cupos ni la excepción Senior(3)+Initial(1) de esta escuela, y sus indicadores no equivalen a una medición del aprendizaje en buceo. El aporte del presente trabajo consiste en adaptar e integrar criterios de cobertura, equidad, continuidad y acompañamiento a este caso operativo; no se afirma la inexistencia de antecedentes a partir de una revisión no exhaustiva, sin embargo la autora no encontro bibliografia sobre distribucion equitativa de trabajo en el ambito del buceo recreativo.

### 3.4. Programación lineal entera y branch and cut

Un problema de programación lineal entera mixta optimiza una función lineal sujeta a restricciones lineales, donde algunas variables deben tomar valores enteros. La programación entera mixta es NP-difícil en general; su resolución exacta puede requerir tiempos elevados, dependiendo del tamaño y de la estructura de la instancia (Wolsey, 2020).

Para resolver el modelo se utilizó IBM ILOG CPLEX. La búsqueda entera combina ramificación, cotas y cortes, junto con otras estrategias del solver; el esquema de *branch and cut* permite explicar estos fundamentos (IBM, s.f.). Se distinguen dos ideas:

- **Ramificación (*branch and bound*).** Se resuelve la relajación lineal del problema, ignorando la integralidad. Si alguna variable entera toma un valor fraccionario, el problema se divide en subproblemas que excluyen ese valor, generando un árbol de búsqueda. Cada nodo del árbol aporta una cota del mejor valor alcanzable en su subárbol, y los nodos cuya cota no puede mejorar a la mejor solución entera conocida se descartan.
- **Planos de corte.** Durante la búsqueda pueden agregarse desigualdades válidas que eliminan soluciones fraccionarias sin excluir soluciones enteras admisibles. Esto ajusta la cota y reduce la cantidad de nodos a explorar.

Una vez encontrada una solución entera factible, el solver conserva la mejor conocida, denominada incumbente, y la compara con la cota disponible del óptimo. La separación relativa entre sus valores es la **brecha de optimalidad** (*gap*). Una brecha que satisface una tolerancia establecida acredita un nivel de precisión aceptado, **no necesariamente un óptimo exacto**. CPLEX permite detener la búsqueda por límite de tiempo o por brecha aceptable. En este trabajo se usan tolerancias de brecha relativa y absoluta y un presupuesto compartido entre etapas, como se precisa en la sección 4.3.

---

## 4. El proyecto

### 4.1. La escuela de buceo y su operación

El caso de aplicación es Big Blue Diving, ubicada en Koh Tao, Tailandia. Su sitio institucional describe actividades de enseñanza recreativa, formación profesional, buceo técnico y conservación (Big Blue Diving, s.f.). El estudio se limita a tres cursos recreativos y a las condiciones operativas documentadas para el modelo; no representa todos los servicios de la escuela. Las duraciones, capacidades y remuneraciones empleadas reflejan la práctica de la escuela, no tarifas comerciales publicadas.

La demanda de la evaluación final corresponde al período del **1 de julio al 25 de agosto de 2026**, dividido en cuatro bloques consecutivos de 14 días. En este trabajo se utiliza «quincena» para cada uno de esos bloques, no para las dos mitades de un mes calendario. El Anexo 1 presenta la correspondencia entre fechas y entradas. Los importes monetarios se expresan en **baht tailandés (THB)**.

**Registro histórico y propuesta de funcionamiento.** La autora se desempeña como instructora en Big Blue Diving y como Divemaster en Big Blue Tech, lo que le permitió conocer la operación de forma directa y acceder a los registros utilizados. Esta cercanía facilita el acceso a la información, pero los criterios del modelo se justifican explícitamente en la sección 4.5 y no dependen de su valoración personal. Los datos describen una operación anterior a la aplicación del modelo: en ese período no se aplicaba el régimen de descansos exigido en esta propuesta ni se realizaban mentorías. Por tanto, los descansos obligatorios y el acompañamiento Senior–Initial se incorporan como condiciones y preferencias de la planificación propuesta; no se presentan como una reproducción de prácticas históricas ya implementadas.

La Figura 1 ilustra el registro utilizado para distribuir actividades. Se observan diferencias en la secuencia y cantidad de anotaciones entre instructores, que motivan estudiar cómo se asignan las oportunidades de trabajo. Las celdas vacías corresponden a días libres, pero el registro no permite distinguir de forma consistente si fueron solicitados por el instructor o si no se le asignó trabajo. No deben interpretarse automáticamente como disponibilidad desaprovechada. La imagen tampoco informa cuántos alumnos atendió cada persona ni cuánto ganó, por lo que no demuestra por sí sola inequidad salarial. La ausencia histórica de mentorías surge del conocimiento directo de la operación, no de una deducción basada en los colores o espacios vacíos.

![Fragmento del registro histórico de actividades de la escuela](figuras/contexto_operativo/registro_historico_escuela.png)

*Figura 1. Fragmento del registro de actividades de la escuela entre el 1 y el 29 de julio de 2026, período de las entradas real1 y real2. Fuente: registro interno de Big Blue Diving; se muestran 14 instructores, cuyos nombres se reemplazaron por números que no corresponden a los identificadores del modelo. Abreviaturas de los cursos modelados: BD, Bautismo de Buceo; CONF, 1+2 y 3+4, los tres días del Open Water (sesión en aguas confinadas e inmersiones en aguas abiertas 1–2 y 3–4); AA, Advanced Open Water. OFF indica día libre y SICK, ausencia por enfermedad. Las demás abreviaturas corresponden a actividades fuera del alcance del modelo, como especialidades, formación profesional y buceo técnico. Los fondos de color son marcas de trabajo usadas para transcribir las reservas y no tienen significado operativo. Las celdas vacías no distinguen entre descanso solicitado y falta de asignación. Se utiliza como ilustración del contexto operativo, no como comparación cuantitativa con las salidas del modelo.*

**Plantel.** El plantel de la escuela varía según la temporada. Las cuatro entradas de la evaluación final consideran el mismo conjunto de 17 instructores, cuya composición se presenta a continuación; esta cantidad no se infiere de la captura histórica. La escuela no formaliza una jerarquía de instructores, aunque en la práctica asigna uno o dos alumnos a los menos experimentados; las tres categorías y sus cupos formalizan esa práctica a los fines del modelo.
La categoría determina el cupo de alumnos que cada instructor puede atender en simultáneo. El código admite una cantidad variable de instructores en la entrada de la instancia, pero los cupos se fijan mediante constantes por categoría; no se leen capacidades individuales del archivo de instancia.

| Categoría | Instructores en la evaluación final | Cupo de alumnos simultáneos |
|---|:---:|:---:|
| Senior | 6 | 4 |
| SemiSenior | 7 | 3 |
| Initial | 4 | 2 |

Estos cupos son condiciones operativas adoptadas para el caso. No se presentan como límites legales generales de Tailandia ni como una transcripción de estándares de certificación, cuya aplicación depende del curso y de las condiciones de enseñanza.

**Cursos.** El modelo considera tres cursos, que pueden contratarse por separado o encadenados en progresiones:

| Curso | Descripción | Duración | Pago base al instructor por alumno (THB) |
|---|---|---|:---:|
| BD | Bautismo de Buceo (*Basic Diver*) | 1 día | 800 |
| OW | Open Water Diver | 3 días | 2000 |
| AOW | Advanced Open Water Diver | 2 días | 2200 |

Las duraciones y los pagos son constantes del código; modificarlos requiere ajustar esas definiciones y verificar su coherencia. La entrada JSON no establece tarifas individuales por instancia. Otros cursos, como Nitrox o Deep, quedan fuera del alcance; incorporarlos requeriría representar sus duraciones, pagos y requisitos específicos de habilitación.

Una reserva puede contratar una de seis rutas: BD, OW, AOW, BD → OW, OW → AOW o BD → OW → AOW.

Los cursos de una progresión se dictan en días consecutivos. Por el primer curso de la ruta, el instructor cobra el pago base completo; por los siguientes, el pago base con un 10 % de descuento. Además, recibe un bono de 500 THB por alumno en cada transición entre cursos, que premia acompañar al alumno a lo largo de la progresión.
En el modelo propuesto, las progresiones que terminan en AOW (OW → AOW y BD → OW → AOW) obligan al instructor a descansar el día siguiente a su finalización.
Según la descripción operativa del caso, un alumno puede decidir continuar su formación después de comenzar un curso. Esa práctica motiva representar progresiones y remuneración por continuidad. Sin embargo, en el modelo la ruta completa se conoce al planificar; las decisiones de continuar que surjan durante la ejecución requerirían replanificación. El descuento y el bono anteriores definen el pago al instructor utilizado en los cálculos, y no deben confundirse con el precio comercial del curso.

| Ruta | Duración | Pago al instructor por alumno (THB) |
|---|---|---|
| BD | 1 día | 800 |
| OW | 3 días | 2000 |
| AOW | 2 días | 2200 |
| BD → OW | 4 días | 3100 |
| OW → AOW | 5 días | 4480 |
| BD → OW → AOW | 6 días | 5580 |

El pago por alumno es la remuneración que recibe el instructor por cada alumno de la reserva que atiende. Por lo tanto, el ingreso de un instructor en la quincena es la suma de los pagos por los alumnos asignados, y el reparto de reservas determina directamente la distribución de ingresos del plantel. Por eso la equidad de ingresos es el eje de la función de calidad.

**Horizonte y reglas operativas propuestas.** La planificación se hace por quincenas de 14 días. Las siguientes reglas definen los planes admitidos por el modelo. Algunas formalizan prácticas de la escuela y otras, como el régimen de descansos, introducen condiciones para la propuesta; no describen en conjunto el régimen aplicado al producirse el registro histórico:

1. Una reserva se acepta con **todos** sus alumnos o no se acepta. En la revisión actual, las reservas de hasta tres alumnos requieren instructor único; las de cuatro admiten Senior(4) o Senior(3)+Initial(1), y las de cinco o más admiten varios instructores de la misma sesión. La futura asignación de barcos deberá mantener juntos a los integrantes de cada reserva.
2. Un instructor dicta a lo sumo una sesión por día. La discretización diaria no representa turnos de mañana y tarde ni permite dos sesiones en una misma jornada.
3. En todo intervalo de siete días, un instructor trabaja como máximo seis, contando trabajo nuevo y heredado y el historial anterior.
4. Quien dicta OW → AOW o BD → OW → AOW descansa el día siguiente a su finalización, aunque todavía no haya trabajado seis días. Ese día libre también satisface el descanso de la regla anterior; no se exige duplicarlo. Esta regla no se extiende al curso AOW aislado.
5. Las reservas que coinciden en fecha de inicio y ruta pueden compartir una misma clase. En ese caso, el cupo del instructor se aplica a la suma de alumnos de todas las reservas que atiende en esa clase.
6. Los cursos que empiezan al final de la quincena continúan en la siguiente, y ese trabajo, junto con los descansos que genera, se traslada como compromiso heredado.
7. El trabajo heredado de la quincena anterior ocupa al instructor, pero no se vuelve a remunerar, porque ya se contabilizó cuando se aceptó la reserva. El ingreso nuevo se suma al registro acumulado, utilizado para el mínimo global y la dispersión de equidad.

### 4.2. Descripción del modelo

Esta sección presenta la formulación completa del modelo. La sección 4.3 define su resolución en dos etapas. El Anexo 2 reúne detalles de implementación y la formulación alternativa de objetivo único.

#### 4.2.1. Conjuntos y parámetros

**Calendario**

- $\mathcal{D}^{Q} = \{1, \dots, 14\}$: días de la quincena. Toda reserva empieza en uno de estos días.
- $\mathcal{D} = \{1, \dots, 21\}$: días del modelo. La ruta más larga, BD → OW → AOW, dura seis días: si comienza el día 14 ocupa los días 14 a 19 y su descanso obligatorio cae el día 20. El día 21 se conserva como margen de calendario.
- $\mathcal D^{hist}=\{-5,\ldots,0\}$: seis días anteriores al inicio del horizonte; el día 0 es el inmediatamente anterior a la nueva quincena.

**Instructores**

- $\mathcal{I}$: conjunto de instructores; $k(i)$: categoría del instructor $i$.
- $\mathcal K=\{\mathrm S,\mathrm{SS},\mathrm I\}$: categorías Senior, SemiSenior e Initial.
- $\mathcal I_c=\{i\in\mathcal I:k(i)=c\}$: instructores de la categoría $c\in\mathcal K$; estos conjuntos forman una partición del plantel.
- $\mathcal K^+=\{c\in\mathcal K:|\mathcal I_c|>0\}$ y $\mathcal K^{disp}=\{c\in\mathcal K:|\mathcal I_c|>1\}$: categorías presentes y categorías con dispersión interna, respectivamente.
- $q_i$: cupo de alumnos simultáneos del instructor $i$: 4 si es Senior, 3 si es SemiSenior y 2 si es Initial.

**Reservas** 
Sea $\mathcal G$ el conjunto de reservas conocidas al planificar. Para cada reserva $g\in\mathcal G$:

- $n_g\in\mathbb Z_{\geq1}$: cantidad de alumnos;
- $s_g\in\mathcal D^Q$: día de inicio;
- $r_g$: ruta;
- $\ell_g$: duración en días;
- $A_g = \{s_g, \dots, s_g + \ell_g - 1\}$: días que ocupa;
- $v_g\geq0$: pago al instructor por cada alumno atendido. Si $r_g=(c_1,\dots,c_{|r_g|})$ es la secuencia de cursos de la ruta y $p_c$ el pago base del curso $c$ (sección 4.1), $v_g=p_{c_1}+\sum_{k=2}^{|r_g|}0{,}9\,p_{c_k}+500\,(|r_g|-1)$. Por ejemplo, para OW → AOW, $v_g=2.000+0{,}9\cdot2.200+500=4.480$;
- $\mathcal{G}^{P}$: reservas de progresión que terminan en AOW.

**Sesiones potenciales**
Las reservas se agrupan en sesiones potenciales $h\in\mathcal H$ cuando coinciden el inicio y la ruta. Una reserva no compartible forma su propia sesión. Los conjuntos $\mathcal G_h$ forman una partición de las reservas; las reservas de una misma sesión tienen la misma agenda de cursos.

- $\mathcal{G}_h$: reservas de la sesión $h$;
- $h(g)$: sesión de la reserva $g$;
- $A_h$: días de la sesión; $e_h = \max A_h$;
- $\mathcal H_d=\{h\in\mathcal H:d\in A_h\}$: sesiones potenciales que ocuparían el día $d$ si se dictan;
- $\mathcal H^P=\{h\in\mathcal H:\mathcal G_h\cap\mathcal G^P\ne\emptyset\}$: sesiones de progresión que terminan en AOW.

**Compromisos heredados**

- $\mathcal{D}^{prev}_i$: días con trabajo heredado;
- $\mathcal{U}_i$: días de descanso obligatorio heredado o de indisponibilidad.
- $w_{id}\in\{0,1\}$, para $d\in\mathcal D^{hist}$: dato de historial que vale 1 si $i$ trabajó el día $d$. Por ejemplo, si un instructor trabajó los dos últimos días de la quincena anterior, $w_{i,-1}=w_{i,0}=1$.

Los conjuntos de trabajo heredado e indisponibilidad deben ser disjuntos para cada instructor. El historial y los compromisos conocidos se validan antes de resolver.

**Pares factibles**
Antes de construir el modelo se descartan las combinaciones imposibles. El par instructor–sesión $(i,h)$ es factible si la sesión no coincide con trabajo heredado ni con días no disponibles del instructor y, cuando se trata de una progresión, si su día de descanso posterior no tiene trabajo heredado:

$$
\Omega^{H} = \Big\{ (i,h) :\ A_h \cap \big(\mathcal{D}^{prev}_i \cup \mathcal{U}_i\big) = \emptyset \ \wedge\ \big( h \notin \mathcal{H}^{P} \vee e_h + 1 \notin \mathcal{D}^{prev}_i \big) \Big\},
\qquad
\Omega = \big\{ (i,g) : (i, h(g)) \in \Omega^{H} \big\}.
$$

Se definen los conjuntos de candidatos:

$$
\mathcal I_g=\{i:(i,g)\in\Omega\},\qquad
\mathcal I_h=\{i:(i,h)\in\Omega^H\},\qquad
\mathcal H_i=\{h:(i,h)\in\Omega^H\}.
$$

El filtrado identifica candidatos compatibles con compromisos fijos. Las restricciones del modelo controlan además las incompatibilidades entre nuevas asignaciones y el descanso móvil.

**Piso de ingresos y cota de remuneración**

- $L\geq0$: ingreso nuevo mínimo deseado, de cumplimiento flexible.
- $\mathcal I^L\subseteq\mathcal I$: instructores a los que se aplica ese piso. En la implementación, si se declara un piso general, $\mathcal I^L=\mathcal I$; si no se declara, $L=0$ y $\mathcal I^L=\emptyset$.
- $\Pi=\sum_{g\in\mathcal G}n_gv_g$: ingreso potencial total de las reservas nuevas, usado como cota para las variables de ingresos.

**Historial de ingresos acumulados.** $C_i\geq0$ es el ingreso reconocido al instructor antes de aceptar las reservas nuevas del período. Se acumula desde el inicio del registro, sin reinicio quincenal, ventana móvil ni descuento temporal. Se define:

$$
E_0=\min_{i\in\mathcal I} C_i,\qquad
C_c^{\min}=\min_{i\in\mathcal I_c}C_i,\qquad
C_c^{\max}=\max_{i\in\mathcal I_c}C_i,\qquad
V_{0c}=C_c^{\max}-C_c^{\min},\qquad V_0=\sum_{c\in\mathcal K^+}V_{0c}.
$$

Si no hay instructores, $E_0=V_0=0$. El campo JSON por instructor es `ingreso_acumulado`, un número finito no negativo. Si falta, se inicia el registro en cero con un aviso; no se infiere que el instructor nunca haya ganado ingresos. Para representar la historia real debe cargarse un saldo consistente con una misma fecha de corte. El saldo corresponde al reconocimiento completo de reservas aceptadas, no necesariamente al efectivo ya cobrado.

**Parámetros de preferencia**
Son pesos no negativos de la función de calidad. La sección 4.5 explica su interpretación y la sección 4.7 justifica el vector seleccionado para la evaluación de cuatro quincenas. Los valores fijados son los siguientes; no se presentan como un óptimo único.

| Parámetro | Valor elegido | Interpretación |
|---|:---:|---|
| $\rho$ | 0,40 | Penalización de la dispersión de ingresos dentro de cada categoría |
| $\gamma_{\text{S}}, \gamma_{\text{SS}}, \gamma_{\text{I}}$ | 200 / 120 / 80 | Premio por la participación de un instructor de cada categoría |
| $\alpha$ | 200 | Premio por cada día-sesión con mentoría Senior–Initial |
| $\beta$ | 1200 | Penalización de la fragmentación de reservas |
| $\eta$ | 1 | Penalización del déficit respecto del piso de ingreso $L$ |
| $\kappa$ | 600 | Penalización por cada jornada nueva comprometida |
| $\lambda_R$ | 1 | Penalización por cada unidad monetaria en que un Initial supera a un SemiSenior |
| $\mu$ | 200 | Penalización por cada día de mentoría individual faltante dentro de la quincena |

La meta $b$ es un entero entre 0 y 14 días, común a los Initial en esta implementación. Se adopta $b=3$ y $\mu=200$ tras la evaluación de sensibilidad y estabilidad (sección 4.7). La meta orienta el reparto del acompañamiento, pero no tiene prioridad absoluta sobre la equidad: se admite un déficit puntual si la mejora de ingresos y las demás preferencias lo justifican. Esta compensación ocurre dentro de la segunda etapa, sin añadir otra prioridad lexicográfica. Los pesos $\gamma$ y $\eta$ se conservan como preferencias declaradas, porque los datos examinados no identifican su magnitud de forma concluyente.

**Ejemplo guía.** Para ilustrar los índices se utiliza una instancia mínima, retomada en las secciones siguientes. Hay tres instructores sin historial, sin compromisos heredados y con saldo previo nulo ($C_i=0$): S1 (Senior, $q=4$), SS1 (SemiSenior, $q=3$) e I1 (Initial, $q=2$). Hay tres reservas:

| Reserva | $n_g$ | Ruta $r_g$ | $s_g$ | $A_g$ | $\ell_g$ | $v_g$ |
|---|---:|---|---:|---|---:|---:|
| $g_1$ | 2 | BD | 3 | $\{3\}$ | 1 | 800 |
| $g_2$ | 2 | BD | 3 | $\{3\}$ | 1 | 800 |
| $g_3$ | 4 | OW → AOW | 10 | $\{10,\dots,14\}$ | 5 | 4.480 |

Como $g_1$ y $g_2$ coinciden en inicio y ruta, forman la sesión potencial $h_1$ con $\mathcal G_{h_1}=\{g_1,g_2\}$; $g_3$ forma $h_2$, con $e_{h_2}=14$. Como $g_3$ es una progresión que termina en AOW, $g_3\in\mathcal G^P$ y $h_2\in\mathcal H^P$: quien la dicte debe descansar el día 15. Sin compromisos previos, todos los pares instructor–sesión son factibles; por ejemplo, $\mathcal I_{h_2}=\{\mathrm{S1},\mathrm{SS1},\mathrm{I1}\}$, aunque la regla para reservas de cuatro alumnos impedirá luego que SS1 atienda $g_3$. El ingreso potencial es $\Pi=2\cdot800+2\cdot800+4\cdot4.480=21.120$.

#### 4.2.2. Variables de decisión

Las variables $x_{ig}$ y $m_{ig}$ se definen para $(i,g)\in\Omega$; $y_{ih}$, para $(i,h)\in\Omega^H$; $a_g$, para $g\in\mathcal G$; y $R_i$, para $i\in\mathcal I$. Las combinaciones fuera de esos conjuntos no pueden asignarse.

- $x_{ig} \in \{0,1\}$: vale 1 si el instructor $i$ atiende alumnos de la reserva $g$.
- $m_{ig} \in \mathbb{Z}_{\ge 0}$: cantidad de alumnos de la reserva $g$ que atiende el instructor $i$.
- $y_{ih} \in \{0,1\}$: vale 1 si el instructor $i$ dicta la sesión $h$.
- $a_g \in \{0,1\}$: vale 1 si la reserva $g$ se cubre por completo.
- $R_i \ge 0$: ingreso nuevo del instructor $i$.
- $S_i=C_i+R_i$: expresión lineal del saldo, es decir, del ingreso acumulado después de las nuevas asignaciones.
- $E\in[E_0,E_0+\Pi]$: variable auxiliar para el ingreso mínimo acumulado global.

Variables auxiliares de la función de calidad:

- $\underline R_c\in[C_c^{\min},C_c^{\min}+\Pi]$ y $\overline R_c\in[C_c^{\max},C_c^{\max}+\Pi]$, para $c\in\mathcal K^{disp}$: auxiliares para el mínimo y máximo acumulado de cada categoría con más de un instructor.
- $\varphi_i\in\{0,1\}$, para $i\in\mathcal I$: vale 1 si el instructor $i$ dicta al menos una sesión nueva.
- $\theta_h\in\{0,1\}$, para $h\in\mathcal H$: auxiliar que reconoce la mentoría cuando hay al menos un Senior y un Initial asignados a la sesión.
- $u_i\in[0,L]$, para $i\in\mathcal I^L$: auxiliar para el faltante de ingreso respecto del piso $L$.
- $\sigma_h\in\{0,1\}$: presencia de al menos un Senior en la sesión $h$.
- $z_{ih}\in\{0,1\}$, para Initial y sesiones compatibles: coasignación del Initial $i$ con al menos un Senior en $h$.
- $\xi_i\in[0,b]$, para $i\in\mathcal I_{\mathrm I}$: faltante de días de mentoría respecto de $b$. Es distinto del faltante monetario $u_i$.
- $s_R \in [0, \Pi]$: exceso del mayor ingreso nuevo Initial sobre el menor ingreso nuevo SemiSenior.

Las variables auxiliares son continuas salvo las declaradas binarias o enteras. Para presentar la formulación se incluyen todos los términos; la implementación puede omitir los auxiliares de términos con peso cero, sin alterar las asignaciones factibles. $E$ siempre participa en la calidad. Si una categoría tiene a lo sumo un instructor, su dispersión es cero; si falta Senior o Initial, la mentoría es cero; si falta SemiSenior o Initial, el exceso jerárquico de ingresos es cero. Las sumas sobre conjuntos vacíos valen cero. Los indicadores del reporte se recalculan desde las asignaciones incluso cuando su peso es cero. Como excepción, los auxiliares de mentoría individual se conservan con $\mu=0$ y $b>0$, de modo que la anulación de $\mu$ en la sensibilidad use la misma formulación auxiliar. Si no hay Senior, los Initial pueden conservar el déficit completo; si no hay Initial, el déficit agregado es cero.

#### 4.2.3. Restricciones

**Asignación y cobertura íntegra**

(1) Si un instructor toma una reserva, atiende entre 1 y $q_i$ de sus alumnos; si no la toma, ninguno:

$$
x_{ig} \le m_{ig} \le q_i\, x_{ig}, \quad \forall (i,g) \in \Omega;
$$

(2) Atender una reserva implica dictar su sesión:

$$
x_{ig} \le y_{i,h(g)}, \quad \forall (i,g) \in \Omega;
$$

(3) Una reserva se cubre con todos sus alumnos o no se cubre:

$$
\sum_{i \in \mathcal{I}_g} m_{ig} = n_g\, a_g, \quad \forall g \in \mathcal{G}.
$$


**Integridad de reservas y excepción de mentoría**
Las reservas de uno a tres alumnos se asignan completas a un único instructor con capacidad suficiente. Las de cuatro alumnos se asignan a un Senior, o exclusivamente a un equipo Senior–Initial con reparto de tres y un alumno, respectivamente. Las reservas de cinco o más alumnos admiten varios instructores en la misma sesión, respetando sus capacidades agregadas. Compartir sesión entre reservas distintas no autoriza otras divisiones de reservas pequeñas.

(3a) Para cada reserva $g$ con $n_g\leq3$:

$$
\sum_{i\in\mathcal I_g}x_{ig}=a_g.
$$

(3b) Para cada reserva $g$ con $n_g=4$, sean $\mathcal I_g^{\mathrm S}=\mathcal I_g\cap\mathcal I_{\mathrm S}$, $\mathcal I_g^{\mathrm I}=\mathcal I_g\cap\mathcal I_{\mathrm I}$ y $\mathcal I_g^{\mathrm{SS}}=\mathcal I_g\cap\mathcal I_{\mathrm{SS}}$ los candidatos de cada categoría. Se exige:

$$
\sum_{i\in \mathcal I_g^{\mathrm S}}x_{ig}=a_g,\qquad
\sum_{i\in \mathcal I_g^{\mathrm I}}x_{ig}\leq a_g,\qquad
x_{ig}=0\quad(i\in \mathcal I_g^{\mathrm{SS}}),
$$

(3c) El reparto de alumnos para esas reservas cumple:

$$
m_{ig}\geq3x_{ig}\quad(i\in \mathcal I_g^{\mathrm S}),\qquad
m_{ig}=x_{ig}\quad(i\in \mathcal I_g^{\mathrm I}).
$$

Junto con cobertura íntegra, integridad de las variables y capacidades, estas restricciones admiten exactamente Senior(4) o Senior(3)+Initial(1). No requieren nuevas variables binarias. En el ejemplo guía, $g_3$ puede atenderse con S1 solo, o con S1 a cargo de tres alumnos e I1 de uno; SS1 no puede intervenir. Para $n_g\geq5$ se mantienen las restricciones generales de cobertura y capacidad, sin imponer instructor único. La capacidad de cada instructor sigue aplicándose a la suma de todas sus reservas de la sesión.

La excepción habilita la mentoría, pero no obliga a utilizarla: su beneficio se pondera con los demás criterios de calidad. El término de fragmentación sigue penalizando los repartos permitidos, incluida esta excepción; el premio de mentoría puede compensarlo. La mentoría también puede ocurrir entre instructores que atienden reservas distintas de una misma sesión. En una futura extensión con barcos, todo el grupo deberá permanecer en la misma embarcación.


**Capacidad compartida**

(4) En una sesión, el cupo del instructor se aplica a la suma de los alumnos de todas las reservas que atiende:

$$
\sum_{g \in \mathcal{G}_h} m_{ig} \le q_i\, y_{ih}, \quad \forall (i,h) \in \Omega^{H};
$$

(5) No se dicta una sesión sin alumnos asignados:

$$
y_{ih} \le \sum_{g \in \mathcal{G}_h} x_{ig}, \quad \forall (i,h) \in \Omega^{H}.
$$

**Ocupación y descansos**

(6) Un instructor dicta a lo sumo una sesión por día:

$$
\sum_{h \in \mathcal{H}_i \cap \mathcal{H}_d} y_{ih} \le 1, \quad \forall i \in \mathcal{I},\ d \in \mathcal{D};
$$

(7) **Descanso móvil**
Para $d\in\{-5,\dots,0\}$, $w_{id}$ es el dato de historial definido en la sección 4.2.1. Para los días del modelo se define la ocupación:

$$
w_{id}=\mathbf 1_{\{d\in\mathcal D_i^{prev}\}}+\sum_{h\in\mathcal H_i:\ d\in A_h}y_{ih},\qquad d\in\{1,\dots,21\}.
$$

Se exige al menos un día libre en cada ventana de siete días:

$$
\sum_{d=t-6}^{t}w_{id}\le6,\qquad \forall i\in\mathcal I,\quad t=1,\dots,21.
$$

La expresión cuenta trabajo nuevo, heredado e historial. Por (6) y el filtrado de pares, no hay doble ocupación. No requiere binarias diarias adicionales. Las ventanas sobre la extensión controlan los compromisos conocidos y deben revisarse al incorporar nuevas reservas en el período siguiente.

(8) Descanso tras progresión: quien dicta OW → AOW o BD → OW → AOW no trabaja al día siguiente de finalizar:

$$
y_{ih}+\sum_{k\in\mathcal H_i\cap\mathcal H_{e_h+1}}y_{ik}\le1,\qquad \forall h\in\mathcal H^P,\ i\in\mathcal I_h.
$$

El filtrado excluye conflictos con trabajo heredado en ese día. Este descanso cuenta también como día libre de (7); no se exige duplicarlo. El AOW aislado no genera la obligación adicional. En el ejemplo guía, quien atienda $g_3$ no puede tener ninguna sesión el día 15.

**Ingresos**

(9) Ingreso nuevo de cada instructor:

$$
R_i = \sum_{g:(i,g)\in\Omega} v_g\, m_{ig}, \quad \forall i \in \mathcal{I};
$$

(10) Ingreso mínimo acumulado global:

$$
E \le S_i=C_i+R_i, \quad \forall i \in \mathcal{I}.
$$

**Linealización de los términos de calidad**

(11) Dispersión dentro de cada categoría con más de un instructor:

$$
\underline{R}_c \le S_i \le \overline{R}_c, \quad \forall c\in\mathcal K^{disp},\ i\in\mathcal I_c;
$$

(12) Participación:

$$
\varphi_i\leq\sum_{h\in\mathcal H_i}y_{ih}\quad\forall i\in\mathcal I,
\qquad y_{ih}\leq\varphi_i\quad\forall(i,h)\in\Omega^H;
$$

(13) Mentoría:

$$
\theta_h \le \sum_{i \in \mathcal{I}_h \cap \mathcal{I}_{\text{S}}} y_{ih}, \qquad \theta_h \le \sum_{i \in \mathcal{I}_h \cap \mathcal{I}_{\text{I}}} y_{ih},\quad\forall h\in\mathcal H;
$$

(14) Piso flexible de ingreso:

$$
R_i + u_i \ge L, \quad \forall i \in \mathcal{I}^{L};
$$

(15) Jerarquía flexible de ingresos entre SemiSenior e Initial:

$$
s_R \ge R_i - R_j, \quad \forall i \in \mathcal{I}_{\text{I}},\ j \in \mathcal{I}_{\text{SS}}.
$$

Como indicador descriptivo, $J_i^Q$ cuenta las jornadas trabajadas por el instructor $i$ en los días 1 a 14, **incluido** el trabajo heredado. No interviene en la jerarquía de ingresos:

$$
J^{Q}_i = \big\lvert \mathcal{D}^{prev}_i \cap \mathcal{D}^{Q} \big\rvert + \sum_{h \in \mathcal{H}_i} \big\lvert A_h \cap \mathcal{D}^{Q} \big\rvert\, y_{ih}.
$$

Un Initial puede trabajar más días que un SemiSenior sin penalización jerárquica. Se conserva la preferencia de que su ingreso nuevo sea igual o menor: $s_R=\max\{0,\max_{i\in\mathcal I_{\mathrm I}} R_i-\min_{j\in\mathcal I_{\mathrm{SS}}}R_j\}$. Se compara cada Initial con cada SemiSenior, no los promedios de categoría. Es una preferencia flexible: un exceso de ingreso puede aceptarse si lo compensan otros beneficios de calidad; no se garantiza un orden salarial estricto. Esta preferencia jerárquica se mantiene sobre ingresos nuevos del período, mientras que el mínimo global y la dispersión utilizan el acumulado. El piso de (14) también se mantiene por quincena: haber ganado en períodos anteriores no elimina la necesidad de ingresos nuevos.

(16) Meta flexible de mentoría individual. Para cada sesión con candidatos Senior e Initial, se reconoce la presencia Senior:

$$
\sigma_h\leq\sum_{j\in\mathcal I_h\cap\mathcal I_{\mathrm S}}y_{jh},\qquad
\sigma_h\geq y_{jh}\quad\forall j\in\mathcal I_h\cap\mathcal I_{\mathrm S}.
$$

Para cada Initial compatible con esa sesión:

$$
z_{ih}\leq y_{ih},\qquad z_{ih}\leq \sigma_h,\qquad
z_{ih}\geq y_{ih}+\sigma_h-1.
$$

Las sesiones sin candidatos de ambas categorías aportan cero y sus auxiliares pueden omitirse. Se define:

$$
D_i^M=\sum_{h\in\mathcal H_i}|A_h\cap\mathcal D^Q|\,z_{ih},\qquad
D_i^M+\xi_i\geq b,\quad 0\leq\xi_i\leq b\quad\forall i\in\mathcal I_{\mathrm I}.
$$

La restricción de una sesión por instructor y día evita el doble conteo. Varias reservas o varios Senior en una misma sesión no multiplican los días individuales. Solo se contabiliza acompañamiento de reservas nuevas dentro de los días 1–14, incluso si la sesión continúa después. La conjunción es exacta también cuando $\alpha=0$. Se admiten más de tres días y se permite déficit positivo, tanto por escasez de oportunidades como por una compensación favorable con equidad u otras preferencias; no se exige demostrar imposibilidad de alcanzar la meta. Con $b=0$ se omiten estos auxiliares y el déficit es cero. La primera etapa y sus prioridades no cambian. En el ejemplo guía, si S1 e I1 comparten $h_2$, entonces $\sigma_{h_2}=1$ y $z_{\mathrm{I1},h_2}=1$, de modo que $D^M_{\mathrm{I1}}=|\{10,\dots,14\}|=5$ y $\xi_{\mathrm{I1}}=0$; si I1 no participa en $h_2$, $D^M_{\mathrm{I1}}=0$ y $\xi_{\mathrm{I1}}=3$.

#### 4.2.4. Función de calidad

La función de calidad, expresada en unidades monetarias, es:

$$
Q = (E-E_0) - \rho\,(V-V_0) + P + \alpha\, M - \beta\, F - \eta\, \text{Def} - \kappa\, T - \lambda_R\, s_R - \mu\, U,
$$

donde:

- $E$ es el ingreso mínimo acumulado global y $E-E_0$ su mejora respecto del saldo previo (componente inspirado en *max–min*);
- $V = \sum_{c\in\mathcal K^{disp}} \big(\overline{R}_c - \underline{R}_c\big)$ es la suma de los rangos de ingreso acumulado dentro de cada categoría; $V-V_0$ mide su cambio respecto del historial;
- $P = \sum_{i\in\mathcal I} \gamma_{k(i)}\, \varphi_i$ premia que trabajen más instructores;
- $M = \sum_{h\in\mathcal H} \lvert A_h \rvert\, \theta_h$ cuenta los días-sesión en los que un Senior y un Initial trabajan juntos;
- $F = \sum_{g\in\mathcal G} \frac{\ell_g}{n_g} \big( \sum_{i\in\mathcal I_g} x_{ig} - a_g \big)$ mide cuántos instructores adicionales al primero se usan en cada reserva cubierta. Pondera más las reservas largas y relativamente más los grupos chicos;
- $\text{Def} = \sum_{i \in \mathcal{I}^{L}} u_i$ es el déficit total respecto del piso;
- $T = \sum_{i\in\mathcal I} \sum_{h\in\mathcal H_i} \lvert A_h \rvert\, y_{ih}$ es el total de jornadas nuevas comprometidas, incluidas las posteriores al día 14. Una sesión compartida cuenta una sola jornada por instructor y por día, de modo que penalizar $T$ incentiva agrupar reservas compatibles;
- $s_R$ es el exceso de ingreso nuevo Initial sobre SemiSenior; los días no intervienen en esta preferencia;
- $U=\sum_{i\in\mathcal I_{\mathrm I}}\xi_i$ es el déficit individual agregado de mentoría; el verificador usa $\sum_i\max(0,b-D_i^M)$, también cuando $\mu=0$.

**Ejemplo guía: dos planes y su calidad.** Ambos planes cubren las tres reservas ($N=3$) y en los dos SS1 atiende $g_1$ e I1 atiende $g_2$ en la sesión $h_1$.

- **Plan A**, con la excepción Senior(3)+Initial(1): S1 atiende tres alumnos de $g_3$ e I1 el restante. 
  - Entonces $m_{\mathrm{S1},g_3}=3$ y $m_{\mathrm{I1},g_3}=1$; 
  - Los ingresos son 
    - $R_{\mathrm{S1}}=3\cdot4.480=13.440$, 
    - $R_{\mathrm{SS1}}=1.600$ 
    - $R_{\mathrm{I1}}=2\cdot800+4.480=6.080$. 
  - Resulta $E=1.600$, $s_R=6.080-1.600=4.480$, $\theta_{h_2}=1$ y $M=5$, $U=0$, $F=\tfrac54(2-1)=1{,}25$ y $T=1+1+5+5=12$.
- **Plan B**, sin la excepción: S1 atiende los cuatro alumnos de $g_3$. 
  - Los ingresos son 
    - $R_{\mathrm{S1}}=17.920$, 
    - $R_{\mathrm{SS1}}=R_{\mathrm{I1}}=1.600$. 
  - Resulta $E=1.600$, $s_R=0$, $M=0$, $U=3$, $F=0$ y $T=7$.

En ambos planes participan los tres instructores, por lo que $P=200+120+80=400$, y $V=0$ porque cada categoría tiene un solo instructor. Con los pesos de la sección 4.2.1 y sin piso de ingresos:

$$
Q_A=1.600+400+200\cdot5-1.200\cdot1{,}25-600\cdot12-4.480=-10.180,
$$

$$
Q_B=1.600+400-600\cdot7-200\cdot3=-2.800.
$$

Entre estos dos planes, el modelo prefiere B: el premio por cinco días-sesión de mentoría no compensa las cinco jornadas adicionales, la fragmentación de $g_3$ ni que I1 gane más que SS1. El ejemplo muestra también que $Q$ puede ser negativo, porque solo se utiliza para comparar planes con la misma cobertura. [PONER OTRO EJEMPLO]

Restar la constante $E_0-\rho V_0$ no cambia la ordenación de planes ni sus óptimos para una entrada fija. Permite que el objetivo del solver exprese la mejora de equidad y evita que agregar un saldo histórico común infle la escala de la brecha relativa. La implementación utiliza variables desplazadas por $E_0$ y $C_c^{\min}$, y reconstruye los valores acumulados en el reporte. Con $C_i=0$ para todos, la calidad coincide con la de un modelo sin historial salarial. La brecha se refiere a esta calidad centrada, no al total de ingresos acumulados.

Varias variables auxiliares ($E$, $\underline R_c$, $\overline R_c$, $\theta_h$, $u_i$, $s_R$, $\xi_i$) solo están acotadas en un sentido. Al maximizar exactamente $Q$, sus coeficientes positivos de premio o penalización hacen que representen los mínimos, máximos o excesos correspondientes. Esta propiedad depende de que el peso asociado sea positivo; no se presupone al interrumpir la búsqueda ni en la primera etapa. Por eso el verificador recalcula los indicadores directamente desde el plan.

Los conjuntos, dominios, restricciones y términos de calidad anteriores definen el modelo completo. El Anexo 2 complementa su implementación con una correspondencia entre ecuaciones y código y con la cota usada en la formulación alternativa.

### 4.3. Esquema de resolución

La resolución utiliza dos etapas sujetas a las mismas restricciones operativas del MILP:

1. **Cobertura.** Se maximiza $N=\sum_{g\in\mathcal G}a_g$. Si el solver demuestra optimalidad, la cobertura encontrada es la máxima posible. Si termina por tiempo con una solución factible, se conserva la cobertura alcanzada sin afirmar que sea óptima.
2. **Calidad.** Se agrega la restricción de conservar al menos la cobertura encontrada en la primera etapa y se maximiza $Q$. Esta condición conserva la cantidad de reservas, pero no necesariamente sus identidades. El ingreso mínimo se equilibra con las demás preferencias dentro de esta segunda etapa. La solución de la primera etapa se entrega a CPLEX como solución inicial (*MIP start*) de la segunda.

Formalmente, sea $\mathcal X$ el conjunto de variables que satisface los dominios de la sección 4.2.2 y las restricciones (1)–(16), incluidas (3a)–(3c). El procedimiento es:

$$
\text{Etapa 1:}\qquad \max_{z\in\mathcal X}N(z),
$$

$$
\text{Etapa 2:}\qquad \max_{z\in\mathcal X}Q(z)
\quad\text{sujeto a}\quad N(z)\geq\widehat N,
$$

donde $z$ reúne las variables del modelo y $\widehat N$ es la cobertura de la mejor solución factible encontrada en la primera etapa. Solo si se demuestra optimalidad se identifica $\widehat N=N^*$. Si no se encuentra una solución factible, no se inicia la segunda etapa; si esta no devuelve una nueva solución o no queda tiempo para ejecutarla, se conserva el plan de cobertura.

No se agrega una etapa exclusiva de ingreso mínimo ni una etapa de desempate. La solución se informa junto con su estado, su brecha de optimalidad y su tiempo de resolución. Alcanzar la tolerancia no equivale a demostrar optimalidad exacta; finalizar por tiempo tampoco implica que el plan sea infactible.

**Presupuesto de resolución.** El protocolo establece un presupuesto nominal máximo de **1.800 segundos (30 minutos), compartido entre las dos etapas**. Todas las ejecuciones informadas en este trabajo utilizan ese presupuesto por quincena (sección 4.6.5). La etapa de calidad dispone del tiempo restante después de resolver la cobertura. Este presupuesto no incluye la construcción del modelo ni la escritura de los informes; el solver puede exceder ligeramente el límite al finalizar. Se conserva el mejor plan factible disponible y se informa el motivo de terminación.

La primera etapa utiliza tolerancias de brecha cero. En la segunda, la tolerancia relativa predeterminada del código es **0,5 %**, con tolerancia absoluta de **1 unidad**. Estos son criterios de parada, no una precisión garantizada dentro de los 30 minutos. También pueden configurarse un límite adicional por etapa, la cantidad de hilos y la semilla; los parámetros se registran en el informe.

**Interpretación de la brecha.** La brecha de calidad describe la separación relativa entre el valor de $Q$ del plan y la cota del solver; no es un porcentaje de reservas pendientes ni una pérdida equivalente en ingresos. Tampoco permite ordenar preferencias con funciones distintas. La sección 4.8.4 resume la calidad alcanzada.

El método adoptado para este trabajo es la resolución por etapas. La formulación alternativa de objetivo único y su cota se presentan en el Anexo 2 como complemento técnico.

**Descanso móvil implementado.** El modelo exige como máximo seis días consecutivos de trabajo mediante ventanas de siete días. Cuenta historial, trabajo heredado y asignaciones nuevas, incluida la extensión comprometida. Se mantiene el descanso posterior a OW → AOW y BD → OW → AOW; ese descanso también cuenta para la ventana móvil.

**Historial.** Cada instructor debe declarar `historial_trabajo`: lista de días trabajados entre −5 y 0, donde 0 es el día anterior a la nueva quincena. Una lista vacía declara seis días libres. Para pruebas sin historial se permite `--asumir-historial-libre`, registrando el supuesto. El archivo siguiente conserva como historial los días 9–14 del plan; al operar se debe actualizar según lo efectivamente trabajado.

**Mentoría.** Se reportan por Initial los días de coasignación con un Senior en sesiones nuevas dentro de los días 1–14 y su proporción respecto de sus jornadas nuevas en ese intervalo. Sin jornadas nuevas, la proporción es no aplicable. El agregado de días-sesión no debe interpretarse como días de acompañamiento de cada instructor ni como un porcentaje individual de su quincena. Se fija una meta flexible de tres días por Initial; el reporte muestra días recibidos, meta, déficit y cumplimiento. No se exige alcanzar la meta a costa de volver inviable una asignación.

### 4.4. Verificación independiente y encadenamiento de quincenas

**Verificador**
Cada plan producido por el solver se evalúa con una función independiente, que no usa el modelo de optimización. Esta función reconstruye la ocupación diaria de cada instructor a partir de las asignaciones y comprueba:

- la cobertura íntegra de cada reserva cubierta y las reglas de instructor único o reparto permitido según su tamaño;
- el cupo individual y el cupo compartido por sesión;
- que ningún instructor tenga dos sesiones el mismo día ni trabaje sobre días heredados o bloqueados;
- al menos un día libre en cada ventana de siete días, incluido historial y extensión;
- el descanso posterior a las progresiones.

Luego recalcula todos los indicadores y el valor de $Q$, y lo compara con el informado por el solver dentro de la tolerancia. Conviene distinguir **factibilidad verificada** (el plan cumple restricciones duras y sus indicadores fueron recalculados correctamente) de **calidad acreditada por el solver** (brecha objetivo alcanzada). Una solución que termina por tiempo puede ser factible y superar el verificador, aunque el reporte la marque como `confiable=false` por no haber acreditado el criterio de optimización. Para uso operativo automático debe revisarse el estado y no basarse únicamente en la existencia de un plan entero.

**Encadenamiento**
El archivo de continuidad incluye el historial de los seis últimos días del período para verificar el descanso móvil y el ingreso acumulado de cada instructor para la siguiente decisión.

La interfaz distingue dos fuentes: un archivo con el estado completo de los instructores y otro con las reservas y el piso de ingresos del período. El primero contiene categorías, saldos, historial, trabajo pendiente, descansos e indisponibilidades; el segundo no repite el plantel. La salida de estado de una quincena se combina directamente con la demanda de la siguiente. Así se evita copiar manualmente el bloque de instructores o mantener copias divergentes. Esta separación organiza los mismos datos de la formulación y no cambia sus restricciones ni pesos.

Al terminar, el programa genera la entrada de la quincena siguiente. Para cada instructor, el trabajo posterior al día 14 (heredado o nuevo) se traslada desplazado 14 días, con su sesión, curso y distribución de alumnos. Los descansos obligatorios posteriores a progresiones que caen fuera de la quincena se trasladan como descansos, y las indisponibilidades futuras se conservan. Ese trabajo trasladado ocupa al instructor, pero no vuelve a generar ingreso.

Para el período $t$, la continuidad salarial se define como:

$$
C_i^{t+1}=C_i^t+R_i^t.
$$

La entrada contiene $C_i^t$ en `ingreso_acumulado`. El reporte distingue `ingreso_acumulado_anterior`, `ingresos_nuevos` e `ingreso_acumulado`; el JSON siguiente guarda $C_i^{t+1}$ bajo este último nombre. Una reserva que cruza el día 14 se reconoce íntegramente al aceptarla; su continuación posterior no se suma de nuevo. Sin reservas nuevas el saldo se conserva. Repetir una resolución sobre la misma entrada genera una alternativa de saldo siguiente, sin modificar la entrada ni acumular intentos. Solo debe trasladarse a la quincena siguiente el plan adoptado, conciliado con cancelaciones o cambios reales.

Las pruebas automatizadas incluyen casos de historial salarial: asignación al instructor con menor acumulado, dispersión acumulada, reconocimiento único de progresiones, continuidad en varias quincenas, conservación en períodos vacíos, validación de saldos y estabilidad frente a un desplazamiento común del historial. La batería reúne 70 pruebas satisfactorias, documentadas en el Anexo 2. Estos controles no sustituyen una validación longitudinal con salarios históricos reales.

**Validaciones de datos**
Antes de construir el modelo se rechazan los datos inconsistentes. Por ejemplo: trabajo heredado superpuesto con descansos o bloqueos, días fuera de rango, rutas no permitidas, identificadores repetidos, o una ventana de siete días ocupada por trabajo fijo, que haría imposible cumplir el descanso móvil.

### 4.5. Justificación de los criterios de calidad

**Justificación de los criterios y de sus pesos** 
La literatura de programación de personal permite combinar cobertura, preferencias y distribución del trabajo, pero la elección concreta debe responder a la operación de la escuela (Ernst et al., 2004; Van den Bergh et al., 2013). En este caso, fomentar que todos reciban trabajo durante la quincena no exige ocupar a todos en cada sesión. Por ello, se distinguen participación, mentoría y utilización de personal:

| Componente | Necesidad representada | Alcance de la justificación |
|---|---|---|
| $E$ y $\rho V$ | Proteger el menor ingreso acumulado y limitar diferencias acumuladas dentro de categorías | Dimensiones explícitas de equidad; no aseguran igualdad entre categorías |
| $\gamma$ | Favorecer que más instructores reciban reservas nuevas | Participación durante la quincena, sin exigir trabajo diario para todos |
| $\alpha M$ | Favorecer sesiones compartidas Senior–Initial | Oportunidad de acompañamiento; no mide aprendizaje efectivo |
| $\mu U$ | Reducir la falta de acompañamiento de cada Initial respecto de una meta | Preferencia flexible de reparto; no garantiza el cumplimiento ni limita mentorías largas |
| $\beta F$ | Evitar repartos innecesarios dentro de las alternativas permitidas | La integridad de reservas pequeñas se impone mediante restricciones, no mediante este peso |
| $\kappa T$ | Evitar comprometer jornadas adicionales sin beneficio suficiente | Preserva disponibilidad, pero no anticipa demanda futura ni sustituye restricciones de descanso |
| $\eta\,\mathrm{Def}$ | Favorecer un piso de ingresos | El piso es una estimación basada en el costo de vida local (Anexo 1); su adopción operativa requiere validación de la escuela |
| $\lambda_R s_R$ | Favorecer que los Initial ganen igual o menos que los SemiSenior, aunque trabajen más días | Preferencia flexible sobre ingresos nuevos; no se deduce de la equidad ni limita cuánto pueden quedar los Initial por debajo |


Los pesos expresan compensaciones entre criterios y no son constantes obtenidas de las publicaciones. Por ejemplo, un día-sesión adicional de mentoría agrega $\alpha$ unidades a $Q$ y puede compensar una reducción de igual magnitud en el ingreso mínimo, si los demás indicadores permanecen iguales. No representa una remuneración adicional. Fragmentación y jornadas se mantienen separadas porque un instructor puede atender varias reservas en una sola sesión.

**Unidades y escala de los pesos** 
El coeficiente del mínimo se fija en uno y los términos monetarios se expresan en THB. Por ello, $\rho$, $\eta$ y $\lambda_R$ son tasas de intercambio entre magnitudes monetarias; $\gamma$ aporta unidades equivalentes de calidad por instructor participante, $\alpha$ por día-sesión de mentoría, $\kappa$ por jornada comprometida, $\mu$ por día de déficit individual y $\beta$ por unidad del índice $F$. Estas equivalencias sirven para comparar planes y no son pagos ni costos contables. Por ejemplo, con los demás indicadores constantes, una unidad adicional de $V$ reduce $Q$ en 0,40, mientras un día de déficit individual lo reduce en 200. Cambiar la unidad de un indicador exige revisar su peso para conservar el mismo intercambio. Esta explicitación responde a la cautela sobre escalas de Böðvarsdóttir y Stidsen (2026); no equivale a haber estimado estadísticamente los pesos.

La jerarquía se aplica únicamente a los ingresos nuevos. Un Initial puede trabajar más días que un SemiSenior sin penalización por esa comparación. La prioridad entre reservas cortas y progresiones sigue pendiente de definición: la primera etapa cuenta reservas completas y no pondera su duración.

### 4.6. Diseño de la evaluación

Los pesos expresan preferencias operativas y tasas de intercambio, no parámetros que puedan estimarse como un único óptimo a partir de los datos. Su elección se apoya en tres elementos: las prioridades del caso, la sensibilidad de los planes y la estabilidad de las alternativas bajo distintas semillas. El procedimiento distingue la corrección de la implementación de la conveniencia del reparto obtenido.

#### 4.6.1. Datos y condiciones de comparación

Se utilizan cuatro entradas consecutivas con el mismo plantel de 17 instructores: seis Senior, siete SemiSenior y cuatro Initial. Las dos primeras se emplean para seleccionar los pesos; las dos últimas se reservan para la evaluación final y no intervienen en esa selección. Su composición se detalla en el Anexo 1.

| Entrada | Fechas | Reservas | Alumnos | Piso general de ingresos nuevos | Uso |
|---|---|:---:|:---:|---:|---|
| real1 | 1–14 de julio de 2026 | 65 | 161 | 15.000 THB | Selección de pesos y evaluación final |
| real2 | 15–28 de julio de 2026 | 94 | 233 | 16.000 THB | Selección de pesos y evaluación final |
| real3 | 29 de julio–11 de agosto de 2026 | 91 | 246 | 16.000 THB | Evaluación final |
| real4 | 12–25 de agosto de 2026 | 110 | 255 | 18.000 THB | Evaluación final |

Cada secuencia comienza en real1 con saldo cero e historial libre. Cada período siguiente recibe exclusivamente los ingresos, el historial y los compromisos producidos por el plan anterior de la misma configuración. Las demandas y las indisponibilidades externas son iguales para todas las configuraciones, pero el estado heredado puede variar como consecuencia de las decisiones. Real1 y real2 intervienen en la selección de pesos y, por tanto, no constituyen una prueba independiente de generalización.

**Comparabilidad con la operación histórica** 
La asignación realizada por la escuela y los planes del modelo responden a condiciones distintas. Según la experiencia de la autora en la escuela, el régimen de descansos de la propuesta no se aplicaba al obtenerse los datos y las mentorías no formaban parte de esa operación. Además, los días libres del registro no permiten reconstruir todas las indisponibilidades solicitadas. Una diferencia entre resultados históricos y simulados podría deberse a esas condiciones, a la disponibilidad efectiva o a la información conocida en cada momento, además del método de asignación. No se estima, por tanto, un porcentaje de mejora de ingresos, equidad, cobertura o mentoría frente al reparto histórico.

La evaluación estudia factibilidad y distribución bajo las reglas propuestas, utilizando las demandas y estados documentados. Para una comparación cuantitativa futura sería necesario reconstruir alumnos por reserva, pagos, disponibilidad, compromisos iniciales y reservas conocidas al decidir, y evaluar ambos procedimientos con condiciones equivalentes. La Figura 1 se utiliza como contexto cualitativo y motivación del problema.

#### 4.6.2. Verificación funcional

Las pruebas automatizadas comprueban descansos, progresiones, continuidad, integridad de reservas, excepción de mentoría, jerarquía de ingresos, equidad acumulada y conservación de las dos etapas. Para la meta individual se incluyen ausencia de acompañamiento, cumplimiento parcial y completo, sesiones con varios Senior, indisponibilidades, herencia y cruce del día 14. El ejecutor de secuencias se comprueba con datos pequeños, incluyendo su reanudación sin repetir resultados completos.

Cada plan real se somete además al verificador independiente de la sección 4.4: se reconstruyen ocupación, ingresos, mentoría, fragmentación y compromisos siguientes desde las asignaciones. La factibilidad no se deduce del estado de terminación del solver. Un plan que agota el tiempo puede ser válido, aunque su calidad permanezca aproximada.

#### 4.6.3. Vector de referencia y análisis de sensibilidad

El coeficiente de $E$ se fija en uno como referencia de escala. El vector de referencia es $\rho=0{,}20$, $\gamma_{S,SS,I}=(200,120,80)$, $\alpha=200$, $\beta=1200$, $\kappa=600$, $\eta=1$, $\lambda_R=1$ y $\mu=200$, con meta de tres días por Initial. Estos valores se someten a evaluación; no se presentan como constantes derivadas de la bibliografía ni como parámetros estadísticamente estimados.

La sensibilidad examina las ocho familias de pesos sobre la secuencia real1 → real2. Para cada familia se resuelve un nivel inferior, uno superior y su anulación, manteniendo los demás pesos en la referencia. Las anulaciones muestran qué comportamiento se pierde al retirar un criterio; las perturbaciones muestran las compensaciones alrededor de la referencia. Los premios de participación varían juntos, conservando la proporción Senior:SemiSenior:Initial de 5:3:2, que es una preferencia declarada y no se estima. Se mantienen las restricciones, la meta de tres días, los pisos declarados y el coeficiente unitario del mínimo. Son 25 trayectorias independientes (la referencia y tres variantes por familia), con dos quincenas cada una. La sensibilidad individual no explora todas las interacciones entre pesos.

Después, la referencia y dos alternativas seleccionadas se repiten con las semillas 2 y 3, reutilizando la semilla 1 de la sensibilidad con iguales datos, configuración y presupuesto.

#### 4.6.4. Indicadores y reglas de comparación

La comparación parte de factibilidad y cobertura demostrada. Después se examinan ingreso mínimo acumulado, dispersión dentro de las categorías, participación, déficit de ingreso, jerarquía salarial, mentoría individual y agregada, fragmentación y jornadas comprometidas. Se informan asimismo brecha de calidad, motivo de terminación y tiempos.

No se comparan directamente valores de $Q$ calculados con pesos diferentes, y una brecha menor no implica necesariamente mayores ingresos o mejor reparto individual. Las comparaciones de semillas conservan el presupuesto. El cumplimiento exacto de la meta flexible no constituye un filtro de selección: se consideran también magnitud y frecuencia del déficit. La optimalidad de cobertura en cada quincena es condicional al estado recibido y no demuestra optimalidad conjunta de la secuencia. La búsqueda incompleta impide atribuir toda diferencia observada exclusivamente a un peso.

#### 4.6.5. Presupuesto y criterio de selección

Todas las ejecuciones utilizan cuatro hilos, dos etapas, ningún desempate y hasta 1.800 segundos por quincena, compartidos entre cobertura y calidad. La calidad solicita una brecha relativa del 0,5 % y absoluta de una unidad. La construcción y escritura de informes quedan fuera de ese presupuesto. Se conserva el mejor plan factible disponible al terminar.

Se favorecen alternativas que mantengan la cobertura, distribuyan oportunidades de mentoría y presenten un compromiso aceptable entre ingresos y disponibilidad. Aumentar el acompañamiento agregado no basta si se concentra en pocos Initial, y no se justifica ocupar personal adicional sin beneficio suficiente. Una modificación de la referencia debe mostrar un beneficio consistente entre semillas y un costo operativo justificable. La sección 4.7 aplica este criterio; la adopción operativa del vector elegido requerirá contrastar sus compensaciones con la escuela.

#### 4.6.6. Registro y reproducibilidad

El material complementario conserva datos, parámetros, semillas, presupuestos, huellas del código, reportes y registros completos (Anexo 6). El trabajo final presenta el método y los hallazgos que justifican decisiones; las tablas de cada ejecución permanecen fuera del texto principal. Se registran por separado los relojes de CPLEX y del proceso, y se señalan discrepancias antes de comparar tiempos.

### 4.7. Selección de pesos

#### 4.7.1. Sensibilidad sobre real1 → real2

Las 25 trayectorias superaron la auditoría de asignaciones, saldos y compromisos. Todas demostraron coberturas máximas de 65/65 y 93/94, condicionadas al estado de cada quincena. En los 50 planes participaron los 17 instructores y se alcanzaron los pisos de ingresos nuevos. La meta individual de mentoría se cumplió en ambas quincenas en 23 trayectorias, y ocho presentaron alguna inversión salarial Initial–SemiSenior. Estos dos criterios son preferencias flexibles, por lo que sus déficits no invalidan la factibilidad.

La referencia obtiene un mínimo acumulado final de 33.560 THB, una suma de rangos internos de 1.720, 304 jornadas nuevas comprometidas y 37 días-sesión de mentoría, sin déficit de mentoría, piso ni jerarquía. La tabla siguiente resume qué aporta cada peso. Las diferencias también dependen de la búsqueda incompleta y del estado que el primer período transmite al segundo.

| Peso de referencia | Evidencia de la sensibilidad | Interpretación |
|---|---|---|
| $\rho=0{,}20$ | Con cero, la suma de rangos finales aumenta de 1.720 a 17.060. Con 0,40 baja a 1.140, pero el mínimo disminuye 160 y aumenta la fragmentación. | Penalizar la dispersión tiene una función propia; 0,20 y 0,40 pasan a la comprobación de estabilidad. |
| $\gamma=(200,120,80)$ | Participan todos incluso al anular el premio. | Estas demandas no identifican su magnitud; se conserva como preferencia declarada de participación. |
| $\alpha=200$ | Con 400, la mentoría pasa de 37 a 43 días-sesión, con tres jornadas más, mínimo 400 menor e inversión salarial de 80 en real1. Con cero, un Initial recibe solo dos días en real1. | 200 representa un compromiso entre acompañamiento y disponibilidad; aumentarlo no mejora todos los indicadores. |
| $\beta=1200$ | Con cero aumenta la fragmentación; con 600 se ahorra una jornada y se mantiene el mínimo, pero aumenta la dispersión. Con 2400 no mejora la fragmentación frente a la referencia. | Conservar la penalización y contrastar 600 con 1200; la integridad obligatoria sigue garantizada por restricciones. |
| $\kappa=600$ | Sin costo de jornadas se comprometen 331 frente a 304, con igual mínimo final. Subir a 900 ahorra una jornada, pero eleva la dispersión a 3.500. | Hay evidencia para penalizar ocupación adicional; 600 ofrece una referencia de compromiso. |
| $\eta=1$ | Todos alcanzan los pisos, incluso con peso cero. | El valor no queda identificado en estas entradas; se conserva como prioridad operativa. |
| $\lambda_R=1$ | Con cero aparecen excesos Initial–SemiSenior de 80 y 800, frente a cero en la referencia. Con 0,5 aparece un exceso de 80; con 2 no mejora el cumplimiento ya logrado. | Mantener la preferencia salarial; el valor 1 es suficiente en esta trayectoria. |
| $\mu=200$ | Con cero, un Initial recibe dos días en real1. Con 100, 200 y 400 todos alcanzan tres; 100 da menor mínimo final y más dispersión que la referencia. | Mantener 200; el cumplimiento observado no demuestra que sea el único valor válido. |

Las anulaciones de $\alpha$ y $\mu$ muestran por qué se incluye una meta individual además del premio agregado: sin ellas, un Initial queda por debajo de tres días, y aumentar $\alpha$ eleva el volumen de mentoría a costa de jornadas e ingreso mínimo sin garantizar su distribución. A $\gamma$ y $\eta$ no corresponde atribuirles una calibración precisa: entre planes con participación completa, el premio por participación es constante, y el déficit de piso es cero. Su justificación es operativa.

Para la comprobación de estabilidad se seleccionan la referencia y dos alternativas que representan decisiones distintas: mayor igualdad con $\rho=0{,}40$ y menor costo de fragmentación con $\beta=600$, conservando en ambos casos los restantes pesos. La calidad alcanzó la tolerancia del 0,5 % en 19 de las 50 resoluciones, todas del segundo período; las brechas fueron de 0,566–4,729 % en real1 y de 0,454–1,474 % en real2.

#### 4.7.2. Estabilidad y elección

La comparación reúne nueve trayectorias: tres configuraciones con tres semillas cada una. Una trayectoria afectada por una suspensión del equipo durante la ejecución se repitió completa y se excluyó la original. Los 18 planes utilizados superan la auditoría y mantienen cobertura máxima, participación del plantel y pisos de ingresos nuevos. Los corchetes muestran mínimo y máximo del menor ingreso acumulado final entre semillas.

| Configuración | Mínimo acumulado: mediana [rango] | Dispersión final: mediana | Jornadas: mediana | Fragmentación: mediana | Meta individual cumplida en ambas quincenas |
|---|---:|---:|---:|---:|---:|
| Referencia | 33.560 [33.080–33.560] | 2.220 | 303 | 0,622 | 3/3 |
| Solo $\rho=0{,}40$ | 33.400 [33.200–33.480] | 1.380 | 304 | 0,872 | 2/3 |
| Solo $\beta=600$ | 33.400 [33.400–33.560] | 1.560 | 304 | 0,872 | 3/3 |

Elevar $\rho$ reduce la dispersión en las tres comparaciones con igual semilla, en 580, 560 y 840 THB. La mediana pasa de 2.220 a 1.380, una reducción del 37,84 %. La mediana del mínimo acumulado baja de 33.560 a 33.400 (0,48 %), mientras el peor mínimo observado mejora de 33.080 a 33.200. Las jornadas se mantienen en dos semillas y aumentan en una en la restante. El único déficit individual es de un día para I3 en real2 con la semilla 3.

Reducir $\beta$ mejora el peor mínimo observado, de 33.080 a 33.400, reduce la mediana de dispersión a 1.560 y eleva la mediana de mentoría agregada de 37 a 39 días-sesión. A cambio, aumenta la fragmentación en las tres semillas, en parte por la excepción permitida Senior(3)+Initial(1), y el ahorro de jornadas no se repite entre semillas.

**Decisión.** Se elige $\rho=0{,}40$, conservando los demás pesos de la referencia. La reducción de dispersión en las tres semillas respalda esta elección, con cobertura, participación y pisos preservados. La preferencia operativa admite perder un día de mentoría individual si la mejora de equidad lo justifica; por eso la meta permanece en tres y su penalización en 200, sin reducir el objetivo para ocultar el déficit ni aumentar su peso para impedir ese intercambio. La referencia conserva ventajas en la mediana del mínimo y en fragmentación, y $\beta=600$ ofrece un peor mínimo más alto con cumplimiento completo de la meta, pero no reduce la dispersión frente a la referencia en todas las semillas. Se adopta un perfil ya probado, sin combinar cambios no evaluados ni afirmar dominancia.

**Límites.** La referencia y $\beta=600$ presentan un exceso salarial Initial–SemiSenior de 80 THB en real1 con dos semillas, y $\rho=0{,}40$ en una. Ninguna configuración cumple simultáneamente mentoría y ausencia de inversión salarial en todas las trayectorias. Cinco de los 18 planes alcanzan la tolerancia de calidad y trece terminan por tiempo, con brechas de 1,285–3,000 % en real1 y de 0,468–0,912 % en real2. La selección utiliza indicadores operativos, no el orden de valores de $Q$ con pesos distintos. Tres semillas y dos demandas no prueban generalización.

El perfil elegido queda fijado en `parametros_evaluacion_final.json` y se utiliza sin cambios en la evaluación de la sección 4.8, con semilla 1 según el protocolo, no por producir el mejor resultado.

### 4.8. Resultados de la evaluación final de cuatro quincenas

La evaluación final encadena real1 → real2 → real3 → real4, del 1 de julio al 25 de agosto de 2026, con el vector de la sección 4.7 fijo desde el comienzo. Las dos primeras demandas participaron en el desarrollo; las dos restantes no se utilizaron para elegir ni ajustar los pesos. Se mantienen seis Senior, siete SemiSenior y cuatro Initial. Real1 comienza con saldo cero como origen experimental del registro, sin afirmar que no existieran remuneraciones previas, y cada período recibe el estado completo generado por el anterior. Los dos primeros períodos se resuelven nuevamente dentro de la secuencia; sus planes no se sustituyen por los de la selección de pesos.

La ejecución computacional finalizó el 03/12/2026 a las 22:48, hora de Salta, y superó la auditoría de asignaciones, ingresos y continuidad. Utilizó dos etapas, cuatro hilos, semilla 1 y un presupuesto nominal de 1.800 s de optimización por quincena. Los resultados individuales se conservan fuera del cuerpo de la tesis; las tablas siguientes sintetizan una única trayectoria final.

#### 4.8.1. Cobertura, participación e ingresos nuevos

| Quincena | Reservas cubiertas | Alumnos atendidos | Menor ingreso nuevo / piso (THB) | Brecha de calidad |
|---|---:|---:|---:|---:|
| real1 | 65/65 | 161/161 | 15.160 / 15.000 | 2,743 % |
| real2 | 93/94 | 229/233 | 18.000 / 16.000 | 0,698 % |
| real3 | 91/91 | 246/246 | 16.200 / 16.000 | 1,003 % |
| real4 | 110/110 | 255/255 | 18.000 / 18.000 | 2,931 % |

Se cubren **359 de 360 reservas (99,72 %)** y se atienden **891 de 895 alumnos (99,55 %)**. La única reserva pendiente es la `34` de real2, de cuatro alumnos y ruta OW → AOW. La cobertura máxima está demostrada en cada período, condicionada a sus compromisos iniciales. Esto no implica que esa reserva deba quedar excluida en todo plan de cobertura máxima ni que 359 sea el óptimo de una planificación conjunta de las cuatro quincenas.

Los 17 instructores reciben reservas nuevas en cada período y el déficit respecto de los pisos es cero. Tampoco se registran inversiones salariales Initial–SemiSenior: el mayor ingreso Initial y el menor SemiSenior son, respectivamente, 15.280 y 15.840 en real1; 18.800 y 19.600 en real2; 17.200 y 17.400 en real3; y 18.000 y 19.000 en real4. Es cumplimiento observado de una preferencia flexible, no una garantía para otras demandas. El modelo no impone una jerarquía de jornadas: un Initial puede trabajar más días que un SemiSenior sin superar su ingreso.

#### 4.8.2. Evolución de la equidad acumulada

| Quincena | Menor ingreso acumulado (THB) | Rango Senior (THB) | Rango SemiSenior (THB) | Rango Initial (THB) | Suma de rangos $V$ (THB) |
|---|---:|---:|---:|---:|---:|
| real1 | 15.160 | 1.920 | 760 | 120 | 2.800 |
| real2 | 33.280 | 480 | 200 | 720 | 1.400 |
| real3 | 50.200 | 1.400 | 600 | 280 | 2.280 |
| real4 | 68.200 | 800 | 340 | 280 | 1.420 |

La suma de rangos internos termina un **49,29 % por debajo** del valor posterior a la primera quincena. La trayectoria no es monótona: la dispersión baja en real2, aumenta en real3 y vuelve a bajar en real4. Tampoco mejora de igual manera en todas las categorías: el rango Initial final, 280, supera los 120 de real1. El mínimo acumulado aumenta al incorporarse ingresos nuevos; ese crecimiento, por sí solo, no demuestra una distribución más equitativa.

![Evolución de los rangos de ingreso acumulado dentro de cada categoría y de su suma](figuras/evaluacion_final/fig02_dispersion_acumulada.png)

*Figura 2. Evolución de la dispersión acumulada en la secuencia del modelo. Cada rango es la diferencia entre el mayor y el menor ingreso acumulado de su categoría; la línea discontinua muestra su suma. La reducción entre real1 y real4 es una comparación dentro de esta trayectoria, no frente a la operación histórica. Fuente: elaboración propia con los cuatro reportes auditados.*

Los saldos finales se sitúan entre 105.800 y 106.600 para Senior, entre 73.100 y 73.440 para SemiSenior y entre 68.200 y 68.480 para Initial. Los rangos representan aproximadamente 0,75 %, 0,46 % y 0,41 % de la media de cada categoría. La cercanía se observa dentro de las categorías, sin igualar remuneraciones entre categorías distintas.

![Ingreso acumulado final de los 17 instructores, identificado por categoría](figuras/evaluacion_final/fig03_ingresos_acumulados.png)

*Figura 3. Ingresos acumulados al finalizar las cuatro quincenas, partiendo de saldo cero. Los colores identifican categorías con distinta capacidad; la equidad por dispersión se evalúa dentro de cada una. Se representa remuneración reconocida por reservas aceptadas, no necesariamente efectivo cobrado. Los identificadores S1–S6, SS1–SS7 e I1–I4 son etiquetas del modelo y no corresponden a los instructores numerados de la Figura 1. Fuente: elaboración propia con los reportes auditados.*

Un ejemplo de compensación entre períodos es S6, que recibe 17.920 y luego 25.600, frente a S4, que recibe 16.000 y luego 28.000: tras real2 sus acumulados son 43.520 y 44.000. En cambio, todos los Initial reciben 18.000 en real4, por lo que se conserva el rango acumulado de 280 que traían de real3. Estos casos ilustran repartos compatibles con el criterio acumulado; no aíslan su efecto causal frente a un modelo sin historial o frente a la organización manual.

El importe total reconocido a los instructores es **1.423.300 THB**, igual a la suma de los ingresos nuevos de las cuatro quincenas. Se reconoce cada reserva una sola vez, aun si su trabajo continúa en otro período. Estos saldos representan remuneración reconocida por reservas aceptadas, no necesariamente efectivo ya cobrado.

#### 4.8.3. Mentoría, jornadas e integridad de reservas

| Quincena | Jornadas nuevas comprometidas $T$ | Mentoría agregada $M$ | Fragmentación $F$ | Días de mentoría individual: I1 / I2 / I3 / I4 |
|---|---:|---:|---:|---|
| real1 | 130 | 11 | 0,222 | 3 / 3 / 3 / 3 |
| real2 | 174 | 26 | 0,200 | 11 / 7 / 4 / 4 |
| real3 | 171 | 21 | 0,000 | 5 / 8 / 4 / 4 |
| real4 | 177 | 31 | 0,800 | 2 / 9 / 7 / 11 |

![Días de mentoría de cada Initial en las cuatro quincenas y déficit puntual respecto de la meta](figuras/evaluacion_final/fig04_mentoria_individual.png)

*Figura 4. Días de mentoría asignados a cada Initial dentro de cada quincena. El recuadro identifica el único caso por debajo de la meta flexible de tres días: I1 en real4, con dos días. Son oportunidades de acompañamiento planificadas; no se mide su ejecución ni el aprendizaje alcanzado. Fuente: elaboración propia con los reportes auditados.*

La meta de tres días se cumple en **15 de las 16 observaciones instructor–quincena**. El único déficit corresponde a I1 en real4, con dos días. Se mantiene visible y se admite según la preferencia acordada de aceptar un faltante puntual ante una mejora suficiente del reparto; no se reduce la meta ni se recalibran los pesos después de observarlo. Sin una comparación adicional no puede afirmarse que ese día fuera imposible de asignar ni que su pérdida causara la reducción de dispersión. Real4 combina el mayor valor de mentoría agregada con este déficit individual, mostrando que volumen y distribución del acompañamiento son criterios distintos.

$M$ cuenta días-sesión de mentoría sobre la duración completa de las reservas nuevas; la medida individual cuenta días dentro de cada quincena. Por ello no se suman indistintamente ambos indicadores. Se comprometen 652 jornadas nuevas en total: 643 se ubican dentro de los 56 días evaluados y nueve continúan después. La auditoría verifica los descansos, incluido el historial y la extensión. Estas jornadas describen los planes encontrados; sin una referencia comparable no representan un ahorro demostrado frente al reparto manual.

Solo cuatro reservas aceptadas se asignan a más de un instructor: una de nueve alumnos en real1, una de cinco en real2 y dos de cinco en real4. Todas pertenecen a tamaños que admiten reparto; ninguna reserva de hasta cuatro alumnos se divide en esta trayectoria. En real4, el índice 0,8 corresponde a una reserva OW de cinco alumnos atendida por dos instructores durante tres días y otra BD de cinco alumnos atendida por dos instructores durante un día. El índice pondera duración y tamaño, por lo que no equivale al número de reservas divididas. Real3 alcanza cobertura completa sin fragmentación.

#### 4.8.4. Calidad computacional y alcance de los resultados

Las cuatro etapas de cobertura alcanzan optimalidad exacta en menos de dos segundos cada una. Las etapas de calidad finalizan por tiempo y ninguna alcanza la tolerancia relativa del 0,5 % ni acredita calidad óptima exacta. Las brechas, entre 0,698 % y 2,931 %, corresponden a la función ponderada $Q$; no expresan un porcentaje de ingreso que cada instructor podría mejorar. La secuencia completa insume algo más de dos horas, incluyendo preparación y auditoría. No se detectan incidencias temporales: la mayor diferencia registrada entre los relojes de CPLEX y del proceso es inferior a 0,12 s.

La evidencia final es favorable para las dos demandas adicionales: ambas se cubren por completo, participa todo el plantel y se satisfacen los pisos y la preferencia de jerarquía salarial. Sin embargo, se evalúa una sola trayectoria final con personal estable y demandas conocidas. No se demuestra optimalidad conjunta entre quincenas, superioridad frente a un plan manual, aprendizaje efectivo por mentoría ni desempeño bajo cancelaciones o replanificación diaria. Los pesos permanecen como una elección operativa fundamentada, no como valores universalmente óptimos.

La diferencia de reglas documentada en la sección 4.6.1 impide interpretar estos resultados como una comparación directa de desempeño con la escuela. La captura histórica ilustra la organización previa, mientras que los indicadores de esta sección corresponden a planes construidos bajo descansos obligatorios y preferencias explícitas de equidad y mentoría. En particular, el 49,29 % de reducción de dispersión compara dos puntos de la trayectoria del modelo; no estima una mejora respecto de la asignación histórica.

Las entradas, los reportes y la auditoría reproducible de esta secuencia se conservan en el material complementario (Anexo 6).

---

## 5. Conclusiones

### 5.1. Aportes y conclusiones de la evaluación

El trabajo formaliza la asignación quincenal mediante un modelo que combina cobertura de reservas, equidad de ingresos y oportunidades de mentoría. Integra capacidad compartida, integridad de reservas, descansos y continuidad entre períodos, y acompaña cada plan con una verificación independiente. La separación entre el estado de los instructores y la demanda permite trasladar compromisos e ingresos sin copiar manualmente bloques de información.

La evaluación final de cuatro quincenas cubre 359 de 360 reservas y atiende a 891 de 895 alumnos. Los 17 instructores reciben trabajo en cada período; se cumplen los pisos de ingresos y no aparecen inversiones salariales Initial–SemiSenior. La cobertura es máxima para el estado recibido en cada quincena. El menor saldo acumulado final es 68.200 THB y los rangos internos finales son 800 para Senior, 340 para SemiSenior y 280 para Initial. La reducción de la suma de rangos desde 2.800 hasta 1.420 describe una mejora respecto del primer período, con un aumento transitorio en real3 y sin mejora uniforme de todas las categorías.

El análisis distingue preferencias que no son equivalentes. Proteger el menor ingreso no asegura dispersión reducida ni jerarquía salarial; aumentar la mentoría agregada tampoco asegura que las oportunidades se distribuyan entre todos los Initial. La meta individual flexible orienta ese reparto y se cumple en 15 de 16 observaciones de la trayectoria final. El faltante de un día para I1 en real4 es admisible bajo el criterio acordado y no motiva un cambio posterior de pesos. La mentoría sigue siendo un indicador de oportunidad de acompañamiento, no una medida de aprendizaje efectivo.

La sensibilidad sobre datos de desarrollo y la comparación con tres semillas fundamentan elegir $\rho=0{,}40$, manteniendo los demás pesos de la referencia. El perfil se fija antes de evaluar real3 y real4, que alcanzan cobertura completa. La elección reconoce intercambios con ingreso mínimo, jornadas y fragmentación y no demuestra dominancia frente a todos los vectores alternativos. Los pesos de participación y piso se conservan como preferencias declaradas: las demandas examinadas no permiten identificar su magnitud de manera concluyente.

La calidad ponderada permanece aproximada bajo el presupuesto nominal de 30 minutos por quincena. Todas las etapas de calidad terminan por tiempo, con brechas de 0,698 % a 2,931 %, aunque los planes superan la auditoría de factibilidad y continuidad. La remuneración reconocida se conserva entre períodos sin duplicar cursos heredados; nueve jornadas quedan comprometidas para una quinta quincena. El estudio aporta un procedimiento reproducible de apoyo a la decisión y evidencia sobre sus compensaciones en cuatro demandas. La comparación con organización manual, la evaluación en otras temporadas y la replanificación diaria requieren estudios posteriores.

El aporte también consiste en hacer explícitas condiciones que no formaban parte del funcionamiento histórico descrito, como el régimen de descansos y las oportunidades de mentoría. Por esa diferencia y por la ambigüedad de los días libres registrados, no se atribuye al modelo una mejora cuantificada respecto de la escuela. El registro histórico motiva el problema; la evaluación demuestra qué planes se obtienen bajo las condiciones propuestas.

### 5.2. Potenciales líneas de investigación

El modelo admite varias extensiones:

- **Incertidumbre en la demanda.** Incorporar reservas nuevas, cancelaciones y decisiones de continuar una progresión conocidas después del inicio del horizonte.
- **Condiciones ambientales.** Representar suspensiones por clima o estado del mar mediante escenarios y alternativas de reprogramación.
- **Replanificación diaria y estabilidad.** Kraul y Brunner (2023) vinculan planificación formativa y decisiones operativas bajo incertidumbre. Sus dos etapas responden a escenarios y no a las prioridades de este trabajo final. Como extensión propia, se propone actualizar reservas y ausencias, preservar compromisos comunicados y medir cuántas asignaciones cambian. El modelo actual no valida ese procedimiento diario.
- **Recursos adicionales.** Incorporar embarcaciones, equipos y capacidad de piletas. Todos los alumnos de una misma reserva deberán permanecer en el mismo barco, aunque intervengan varios instructores; esta condición todavía no está modelada.
- **Idiomas y habilitaciones.** Representar como restricciones las certificaciones y competencias indispensables para cada curso o idioma requerido; las preferencias opcionales podrían incorporarse a la calidad. Una bonificación no debe compensar la falta de una habilitación necesaria.
- **Formación y aprendizaje.** Distinguir oportunidades de acompañamiento de resultados formativos observados. Siguiendo la línea de Borgonjon y Maenhout (2024), una ampliación podría representar evolución de habilidades, si se dispone de datos para estimarla. La coasignación actual no permite inferir aprendizaje efectivo.
- **Equidad acumulada.** Estudiar altas, bajas, ausencias y cambios de categoría, con saldos iniciales comparables. El acumulado absoluto depende de la antigüedad y del inicio del registro; el modelo no normaliza esas diferencias automáticamente. También corresponde evaluar trayectorias adicionales y comparaciones con políticas de asignación bajo condiciones equivalentes.
- **Integración operativa.** Vincular los datos con el sistema de reservas y conciliar el plan con lo efectivamente realizado. Según la información disponible para el estudio, no se contaba con una API que expusiera todos los datos requeridos; el modelo evaluado utiliza archivos JSON.
- **Escalabilidad.** Evaluar planteles y demandas mayores y, de ser necesario, explorar descomposiciones o heurísticas para obtener planes factibles con presupuestos acotados.


---

## 6. Anexos

**Anexo 1: datos de entrada.** Las cuatro entradas fueron construidas por la autora a partir de los registros de reservas y de actividades de Big Blue Diving (Koh Tao, Tailandia), transcribiendo para cada reserva su fecha de inicio, ruta y cantidad de alumnos. Los identificadores de reservas e instructores son anónimos. El período abarca del 1 de julio al 25 de agosto de 2026, en cuatro bloques de 14 días:

| Entrada | Fechas de los días 1–14 | Uso en la evaluación |
|---|---|---|
| real1 | 01/07/2026–14/07/2026 | Selección de pesos y evaluación final |
| real2 | 15/07/2026–28/07/2026 | Selección de pesos y evaluación final |
| real3 | 29/07/2026–11/08/2026 | Evaluación final con pesos fijados |
| real4 | 12/08/2026–25/08/2026 | Evaluación final con pesos fijados |

El código utiliza días relativos al inicio de cada bloque; las reservas iniciadas dentro de un bloque pueden comprometer trabajo posterior a su cierre. Los importes se expresan en baht tailandeses (THB).

El plantel de 17 instructores (seis Senior, siete SemiSenior y cuatro Initial) es el mismo en las cuatro entradas. Su tamaño y su clasificación en tres categorías se definieron a los fines de este trabajo como una composición aproximada del plantel de la temporada; sus identificadores no corresponden a instructores concretos. La escuela no formaliza esa jerarquía, aunque en la práctica asigna menos alumnos a los instructores menos experimentados.

Los pisos de ingresos nuevos (15.000, 16.000, 16.000 y 18.000 THB por quincena) son una estimación de la autora basada en el costo de vida en Koh Tao: equivalen aproximadamente al alquiler mensual de una vivienda en la isla, que ronda entre 15.000 y 18.000 THB. Su aumento acompaña la temporada alta, que se concentra en la segunda mitad de julio y en agosto. No constituyen una política salarial de la escuela.

Composición de las demandas:

- **real1:** 65 reservas y 161 alumnos: 28 BD, 24 OW, ocho AOW, tres OW → AOW, una BD → OW y una BD → OW → AOW. Por tamaño, 16 reservas individuales, 18 de dos alumnos, 20 de tres, diez de cuatro y una de nueve.
- **real2:** 94 reservas y 233 alumnos: 35 BD, 43 OW, once AOW, dos OW → AOW y tres BD → OW. Por tamaño, once reservas individuales, 40 de dos alumnos, 31 de tres, once de cuatro y una de cinco.
- **real3:** 91 reservas y 246 alumnos: 39 BD, 41 OW, nueve AOW y dos OW → AOW; todos los grupos tienen entre uno y cuatro alumnos.
- **real4:** 110 reservas y 255 alumnos: 41 BD, 49 OW, 18 AOW y dos OW → AOW; incluye dos grupos de cinco alumnos.

Real1 se inicia con historial libre, sin trabajo heredado ni indisponibilidades. Los estados de instructores de real2, real3 y real4 se construyen con la salida del período anterior de cada secuencia. Estas son condiciones declaradas en los datos, no observaciones verificadas de la operación real.

**Anexo 2: implementación y formulación alternativa.** La formulación principal está contenida en las secciones 4.2 y 4.3. Este anexo documenta su relación con `modelo_buceo_cplex.py` y el objetivo alternativo.

| Componente del cuerpo principal | Implementación |
|---|---|
| Conjuntos, pagos, historial y candidatos | `preparar`, `resolver_parametros`, `construir_modelo` |
| (1)–(3): asignación y cobertura | `alumno_min_*`, `cupo_ind_*`, `vinculo_sesion_*`, `cobertura_*` |
| (3a)–(3c): integridad y excepción de mentoría | `reserva_indivisible_*`, `responsable_senior_*`, `aprendiz_unico_*`, `senior_tres_o_cuatro_*`, `aprendiz_un_alumno_*`, `sin_ss_cuatro_*` |
| (4)–(5): capacidad y activación de sesión | `cupo_compartido_*`, `sesion_si_asignado_*` |
| (6)–(8): ocupación y descanso | `una_sesion_dia_*`, `descanso_movil_*`, `descanso_post_*` y filtrado de candidatos |
| (9)–(10): ingresos | `ingreso_*`, `min_global_*` |
| (11)–(14): calidad | `R_min_*`, `R_max_*`, `participa_si_asignado_*`, `participacion_*`, `mentoria_senior_*`, `mentoria_initial_*`, `proteccion_ingreso_*` |
| (15): jerarquía de ingresos | `jerarquia_ingresos_*` |
| (16): mentoría individual flexible | `presencia_senior_*`, `acomp_*`, `meta_mentoria_*` |
| Resolución y verificación | `resolver_en_etapas`, `evaluar_plan`, `verificar_resultado` |

La implementación puede omitir auxiliares de criterios con peso cero y restricciones redundantes en conjuntos vacíos o unitarios, con la excepción de mentoría individual indicada en la sección 4.2.2. Estas simplificaciones preservan las asignaciones admisibles y permiten reducir el tamaño del modelo.

**Objetivo alternativo y cota.** El modo de objetivo único maximiza $Z=2N+Q/B$. Se construyen las cotas:

$$
P_{\max}=\sum_{i\in\mathcal I}\gamma_{k(i)},\qquad
M_{\max}=\sum_{h\in\mathcal H}|A_h|,\qquad
F_{\max}=\sum_{g\in\mathcal G}\frac{\ell_g(n_g-1)}{n_g},
$$

$$
T_{\max}=\sum_{h\in\mathcal H}|A_h|\min\left\{|\mathcal I|,\sum_{g\in\mathcal G_h}n_g\right\}.
$$

La cota de fragmentación usa que cada instructor asignado recibe al menos un alumno; la de jornadas limita el número de instructores de una sesión por su cantidad de alumnos y por el tamaño del plantel. Son cotas conservadoras, no valores que deban alcanzarse.

Sean $\delta_R=1$ si existen SemiSenior e Initial y $0$ en caso contrario, y:

$$
U_Q=\Pi+\rho\sum_{c\in\mathcal K^+}\min\{V_{0c},\Pi\}+P_{\max}+\alpha M_{\max},\qquad
C_Q=\rho|\mathcal K^+|\Pi+\beta F_{\max}
+\eta L|\mathcal I^L|+\kappa T_{\max}+\lambda_R\Pi\delta_R+\mu b|\mathcal I_{\mathrm I}|.
$$

El ingreso nuevo no supera $\Pi$, por lo que $0\le E-E_0\le\Pi$. Para cada categoría, $-\min\{V_{0c},\Pi\}\le V_c-V_{0c}\le\Pi$. Con estas cotas para la calidad centrada y las anteriores para los demás términos, se cumple $-C_Q\leq Q\leq U_Q$. La implementación usa $B=\max\{1,U_Q+C_Q\}$, calculado por `calcular_B`. Así, una diferencia de calidad entre dos planes no supera $B$ en valor absoluto. Una reserva adicional aporta 2 a $Z$, mientras que una pérdida de calidad aporta a lo sumo 1 en magnitud; con resolución exacta se preserva la prioridad de cobertura. Si no hay reservas o instructores, el programa resuelve directamente el caso vacío.

El nuevo término de la cota usa $0\leq U\leq b|\mathcal I_{\mathrm I}|$. Esta formulación alternativa no sustituye el procedimiento en dos etapas adoptado en la tesis. Las garantías algebraicas no eliminan la necesidad de controlar las tolerancias y la precisión numérica del solver.

**Pruebas de implementación.** La batería vigente reúne 70 pruebas sobre reglas operativas, mentoría, equidad acumulada, continuidad, ejecución y entradas separadas. El registro del 03/12/2026 muestra resultado satisfactorio en `.venv-cplex222` y se conserva en `resultados_revision/verificacion_entradas_separadas/pruebas_70.log`, junto con `verificacion.json`. Se distingue esta comprobación funcional de la auditoría de los cuatro planes finales. Los cambios de presentación no alteran los planes archivados.

**Anexo 3: ejemplo de plan resultante.** Se presenta el plan de real1 de la evaluación final, con el perfil seleccionado, semilla 1 y el presupuesto de la sección 4.8. Los días 1–14 corresponden al 1–14 de julio de 2026. La columna de trabajo cuenta jornadas dentro del bloque y la de mentoría enumera los días de acompañamiento para Initial. Los días libres son los días sin trabajo asignado del plan, sin atribuirles una solicitud personal.

| Instructor | Categoría | Ingreso nuevo (THB) | Jornadas trabajadas (1–14) | Días libres (1–14) | Días de mentoría (1–14) |
|---|---|---:|---:|---|---|
| S1 | Senior | 17.600 | 4 | 1, 2, 3, 4, 6, 8, 9, 10, 11, 12 | — |
| S2 | Senior | 17.800 | 5 | 1, 2, 3, 5, 6, 7, 8, 9, 12 | — |
| S3 | Senior | 16.800 | 4 | 1, 2, 3, 6, 7, 8, 9, 10, 11, 12 | — |
| S4 | Senior | 16.000 | 6 | 1, 5, 6, 7, 8, 9, 10, 11 | — |
| S5 | Senior | 16.000 | 4 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 | — |
| S6 | Senior | 17.920 | 5 | 6, 7, 8, 9, 10, 11, 12, 13, 14 | — |
| SS1 | SemiSenior | 16.000 | 8 | 1, 2, 3, 8, 9, 13 | — |
| SS2 | SemiSenior | 16.000 | 9 | 1, 2, 3, 10, 14 | — |
| SS3 | SemiSenior | 16.600 | 9 | 5, 9, 10, 11, 12 | — |
| SS4 | SemiSenior | 16.300 | 7 | 6, 7, 8, 9, 10, 11, 12 | — |
| SS5 | SemiSenior | 16.000 | 8 | 1, 4, 8, 9, 13, 14 | — |
| SS6 | SemiSenior | 15.840 | 6 | 1, 3, 4, 5, 6, 7, 8, 14 | — |
| SS7 | SemiSenior | 16.400 | 8 | 2, 3, 7, 8, 10, 12 | — |
| I1 | Initial | 15.280 | 11 | 1, 2, 8 | 10, 11, 13 |
| I2 | Initial | 15.200 | 10 | 1, 2, 8, 12 | 7, 13, 14 |
| I3 | Initial | 15.200 | 8 | 1, 5, 6, 7, 9, 10 | 4, 13, 14 |
| I4 | Initial | 15.160 | 9 | 1, 2, 3, 10, 11 | 12, 13, 14 |

La sesión H011, del día 4 y ruta BD, atiende la reserva `015`, de nueve alumnos: S2 tiene cuatro a cargo, SS3 tres e I3 dos. El reparto está permitido por tratarse de una reserva de cinco o más alumnos y mantiene a todos en la misma sesión, con acompañamiento Senior–Initial. No demuestra coincidencia de embarcación, recurso todavía no modelado. El reporte completo contiene 37 sesiones y el detalle por reserva.

**Anexo 4: compromisos para la quincena siguiente.** El plan del ejemplo anterior genera la entrada de la quincena siguiente. Traslada nueve jornadas: S1 continúa la reserva `063` y S5 la `064` los días 1 y 2 del bloque siguiente, equivalentes al 15 y 16 de julio; S2 continúa `057`, S3 `056`, SS4 `065`, I2 `055` e I3 `058` el día 1, 15 de julio. No se trasladan descansos obligatorios posteriores a progresiones ni otras indisponibilidades en este caso.

El archivo desplaza al intervalo −5 a 0 el historial de los días 9–14 y conserva el ingreso acumulado individual. Los saldos suman 276.100 THB, reconocidos una sola vez por las reservas aceptadas en real1. La continuación heredada ocupa jornadas sin volver a generar remuneración. Ese estado completo, combinado con la demanda y el piso de real2, define la entrada siguiente; no se reutiliza el estado de otra configuración. La auditoría verifica esta continuidad para los cuatro períodos.

**Anexo 5: uso del programa.** Los ejemplos requieren `historial_trabajo` por instructor. Para archivos sin ese campo, agregar `--asumir-historial-libre`; se registra la suposición y no se modifica el archivo original.

**Entrada separada.** `datos_separados/instructores_iniciales.json` contiene el plantel y su estado inicial, con saldo cero explícito. Los archivos `datos_separados/reservas_real1.json` a `reservas_real4.json` contienen únicamente la demanda y las condiciones de cada período. Se valida o ejecuta usando ambos archivos:

```bash
python modelo_buceo_cplex.py --instructores datos_separados/instructores_iniciales.json --reservas datos_separados/reservas_real1.json --parametros parametros_evaluacion_final.json --validar
python modelo_buceo_cplex.py --instructores datos_separados/instructores_iniciales.json --reservas datos_separados/reservas_real1.json --parametros parametros_evaluacion_final.json --salida-siguiente datos_separados/instructores_siguiente_real1.json
python modelo_buceo_cplex.py --instructores datos_separados/instructores_siguiente_real1.json --reservas datos_separados/reservas_real2.json --parametros parametros_evaluacion_final.json --salida-siguiente datos_separados/instructores_siguiente_real2.json
```

En este modo la salida siguiente contiene solo `instructores`. También se admite como estado un archivo que incluya `grupos: []`: se toma su plantel completo, mientras el piso procede del nuevo archivo de reservas y los pesos del perfil indicado. Las nuevas ausencias se incorporan al estado correspondiente sin borrar compromisos heredados; sus conflictos se validan antes de resolver. No se generan por anticipado estados reales de las quincenas siguientes. El ejecutor de cuatro períodos admite igualmente `--instructores` y cuatro rutas mediante `--reservas`.

**Archivo único.** El programa también acepta un único archivo con instructores y reservas:

```bash
# Validar los datos sin resolver (no requiere CPLEX)
python modelo_buceo_cplex.py --datos reservas.json --validar

# Resolver por etapas con presupuesto total de 30 minutos
python modelo_buceo_cplex.py --datos reservas.json --modo etapas \
    --tiempo-total 1800 --brecha 0.005 --brecha-abs 1 --log
```

La salida del programa debe interpretarse conjuntamente con el campo `resolucion.etapas`, la brecha final y la verificación independiente: una solución que termina por límite de tiempo puede ser factible sin cumplir la tolerancia objetivo.

**Ingreso acumulado.** Cada instructor puede incluir `"ingreso_acumulado": 20000`. El importe es el saldo previo al período que se va a resolver. La entrada siguiente lo actualiza automáticamente. Se incluye el ejemplo sintético `tests_json/ejemplo_equidad_acumulada.json`. Si una entrada carece de este campo, el registro se inicia en cero con un aviso, sin recuperar la historia salarial previa. En la interfaz separada, el estado completo de una quincena adoptada se combina con el archivo de reservas de la siguiente; no se agregan reservas al archivo de instructores.

**Verificación y reproducción.** Desde la carpeta del programa y con el entorno de CPLEX activado, la batería funcional y el análisis de los resultados archivados se ejecutan así:

```bash
python -m unittest test_modelo_buceo_revision test_mentoria_individual test_validacion_mentoria test_equidad_acumulada test_encadenamiento_real test_calibracion_encadenada test_evaluacion_final test_entradas_separadas -v
python resultados_revision/analisis_evaluacion_final/analizar.py
```

El segundo comando reconstruye la síntesis a partir de las soluciones archivadas; no inicia nuevas optimizaciones. Para preparar una nueva reproducción de los cuatro períodos con entradas separadas y carpeta propia:

```bash
python ejecutar_evaluacion_final.py \
    --instructores datos_separados/instructores_iniciales.json \
    --reservas datos_separados/reservas_real1.json datos_separados/reservas_real2.json datos_separados/reservas_real3.json datos_separados/reservas_real4.json \
    --parametros parametros_evaluacion_final.json \
    --carpeta resultados_revision/reproduccion_final_nueva \
    --tiempo-total 1800 --hilos 4 --semilla 1 --preparar
```

La preparación valida y organiza los datos sin resolver. Retirar `--preparar` inicia la secuencia con el mismo comando y carpeta. Este ejecutor reproduce el experimento desde saldo cero; no debe confundirse con una continuación operativa que ya tenga historia salarial. Los cambios de datos, código o protocolo requieren una carpeta nueva. La sensibilidad de pesos se ejecuta por separado con `calibrar_encadenamiento.py`, y su comprobación de estabilidad, con `resultados_revision/analisis_validacion_encadenada/ejecutar_y_analizar.py`.

**Anexo 6: material complementario y reproducibilidad.** Los reportes y las tablas de cada ejecución se conservan fuera de la tesis, en `resultados_revision/`. La sensibilidad de pesos de la sección 4.7.1 se conserva en `analisis_calibracion_encadenada`; la comprobación de estabilidad y la decisión de pesos de la sección 4.7.2, en `analisis_validacion_encadenada`; la secuencia final de cuatro quincenas, en `campana_08_evaluacion_final`, y su auditoría y síntesis reproducible, en `analisis_evaluacion_final`. Los comandos de reproducción se describen en el Anexo 5.

La Figura 1 conserva la captura del registro con los nombres reemplazados por números, sin modificar el resto de sus celdas, en `figuras/contexto_operativo/`. Las Figuras 2–4 se generan con `resultados_revision/analisis_evaluacion_final/generar_figuras.py`, a partir de `analisis.json`, sin nuevas optimizaciones. Se conservan en PNG y SVG en `figuras/evaluacion_final/`, junto con las huellas de sus fuentes. Ninguna cifra de los resultados del modelo se calcula a partir de la captura histórica.

El entorno de evaluación utiliza Python 3.12.10, CPLEX 22.2.0.0 y cuatro hilos. El inventario del equipo registra un Mac17,5, 8 GiB de memoria, seis CPU lógicas y macOS 26.6.2. Estos datos permiten caracterizar el entorno, pero no reconstruyen la carga ni los eventos del sistema durante cada ejecución. Los registros conservan por separado factibilidad, tolerancia alcanzada e incidencias temporales.

---

## 7. Referencias bibliográficas

- Bailey, M. D., & Michaels, D. (2019). An optimization-based DSS for student-to-teacher assignment: Classroom heterogeneity and teacher performance measures. *Decision Support Systems*, 119, 60–71. https://doi.org/10.1016/j.dss.2019.02.006
- Bertsimas, D., Farias, V. F., & Trichakis, N. (2011). The price of fairness. *Operations Research*, 59(1), 17–31. https://doi.org/10.1287/opre.1100.0865
- Big Blue Diving. (s.f.). [*Our Koh Tao dive school*](https://www.bigbluediving.com/about-us/our-koh-tao-dive-center/). Consultado el 4 de diciembre de 2026.
- Böðvarsdóttir, E. B., & Stidsen, T. (2026). [A review of multi-objective optimization methods for personnel rostering problems](https://doi.org/10.1007/s10951-025-00845-0). *Journal of Scheduling*, 29, 1–19.
- Borgonjon, T., & Maenhout, B. (2024). [The impact of dynamic learning and training on the personnel staffing decision](https://doi.org/10.1016/j.cie.2023.109784). *Computers & Industrial Engineering*, 187, 109784.
- Burke, E. K., De Causmaecker, P., Vanden Berghe, G., & Van Landeghem, H. (2004). The state of the art of nurse rostering. *Journal of Scheduling*, 7(6), 441–499.
- Ehrgott, M. (2005). [*Multicriteria Optimization*](https://doi.org/10.1007/3-540-27659-9) (2.ª ed.). Springer.
- Ernst, A. T., Jiang, H., Krishnamoorthy, M., & Sier, D. (2004). Staff scheduling and rostering: A review of applications, methods and models. *European Journal of Operational Research*, 153(1), 3–27. https://doi.org/10.1016/S0377-2217(03)00095-X
- Gülmez, E., Aydin, M. E., Urganci, K. B., Gamoura, S. C., & Koruca, H. I. (2026). Healthcare staff scheduling with work-life balance constraint using multi objective evolutionary algorithms. *Computers & Industrial Engineering*, 220, 112287. https://doi.org/10.1016/j.cie.2026.112287
- IBM. (s.f.). [*Branch and cut in CPLEX*](https://www.ibm.com/docs/en/icos/22.1.1?topic=c-branch-cut-in-cplex-1). Documentación de IBM ILOG CPLEX Optimization Studio. Consultado el 4 de diciembre de 2026.
- Kraul, S., & Brunner, J. O. (2023). Stable annual scheduling of medical residents using prioritized multiple training schedules to combat operational uncertainty. *European Journal of Operational Research*, 309, 1263–1278. https://doi.org/10.1016/j.ejor.2023.02.007
- Krauss, B., Lee, J., & Newman, D. (2013). Optimizing the assignment of students to classes in an elementary school. *INFORMS Transactions on Education*, 14(1), 39–44. https://doi.org/10.1287/ited.2013.0111
- Li, S., Shehadeh, K. S., Curtis, F. E., & Hochman, B. R. (2025). [Equity-promoting integer programming approaches for medical resident rotation scheduling](https://doi.org/10.1007/s10729-025-09736-4). *Health Care Management Science*, 28, 890–929.
- Lodi, A., Olivier, P., Pesant, G., & Sankaranarayanan, S. (2024). [Fairness over time in dynamic resource allocation with an application in healthcare](https://doi.org/10.1007/s10107-022-01904-6). *Mathematical Programming*, 203, 285–318.
- Ongy, E. E. (2017). Optimizing student learning: A faculty-course assignment problem using linear programming. *Journal of Science, Engineering and Technology*, 5, 1–14.
- Özder, E. H., Özcan, E., & Eren, T. (2020). A systematic literature review for personnel scheduling problems. *International Journal of Information Technology & Decision Making*, 19. https://doi.org/10.1142/S0219622020300050
- Reynolds, A. C., Pabel, A., Ferguson, S. A., & Naweed, A. (2021). Causes and consequences of sleep loss and fatigue: The worker perspective in the coral reef tourism industry. *Annals of Tourism Research*, 88, 103160. https://doi.org/10.1016/j.annals.2021.103160
- Tartibu, L. K. (2025). *Multi-objective Optimization Techniques in Engineering Applications: Advanced Methods for Solving Complex Engineering Problems*. Springer. https://doi.org/10.1007/978-3-031-81237-8
- Van den Bergh, J., Beliën, J., De Bruecker, P., Demeulemeester, E., & De Boeck, L. (2013). Personnel scheduling: A literature review. *European Journal of Operational Research*, 226(3), 367–385. https://doi.org/10.1016/j.ejor.2012.11.029
- Van Rossum, B., Chen, R., & Lodi, A. (2023). [Optimizing fairness over time with homogeneous workers (Short Paper)](https://doi.org/10.4230/OASIcs.ATMOS.2023.17). En *23rd Symposium on Algorithmic Approaches for Transportation Modelling, Optimization, and Systems (ATMOS 2023)*. *Open Access Series in Informatics*, 115, 17:1–17:6. Schloss Dagstuhl–Leibniz-Zentrum für Informatik.
- Wolsey, L. A. (2020). [*Integer Programming*](https://www.wiley.com/en-us/integer-programming-2nd-edition-p-9781119606536) (2.ª ed.). Wiley.
