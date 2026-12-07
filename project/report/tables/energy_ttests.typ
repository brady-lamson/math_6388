#set table(
  fill: (x,y) =>
    if x == 0 or y == 0 {gray.lighten(65%)}
)

#figure(
  table(
    columns: 4,
    align: center,
    table.header(
      [**Model**],
      [**Comparison**],
      [**t-statistic**],
      [**p-value**],
    ),
    [Linear Regression],
    [Predictions],
    [-30.9186],
    [< 0.00001],
    table.hline(),
    [],
    [Absolute Error],
    [-0.3689],
    [0.71228],
    table.hline(),
    [Point NN],
    [Predictions],
    [38.3038],
    [< 0.00001],
    table.hline(),
    [],
    [Absolute Error],
    [1.9931],
    [0.04663],
    table.hline(),
    [Probabilistic NN],
    [Predictions],
    [-5.3875],
    [< 0.00001],
    table.hline(),
    [],
    [Absolute Error],
    [-2.1052],
    [0.03563],
  ),
  caption: [Paired hypothesis tests comparing full and deduplicated training models. Bonferroni-corrected significance level: $alpha = 0.00833$.],
) <energy_ttests>