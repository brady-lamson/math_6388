#set table(
  fill: (x,y) =>
    if x == 0 or y == 0 {gray.lighten(65%)}
)

#figure(
  table(
    columns: 5,
    align: center,
    [*Model*], [*Training*], [*RMSE*], [*MAE*], [*NLL*],

    [Linear Regression], [Dedupe], [33.654], [18.761], [—],
    [Linear Regression], [Full], [33.871], [18.734], [—],
    [Point NN], [Dedupe], [34.000], [18.488], [—],
    [Point NN], [Full], [32.788], [18.557], [—],
    [Probabilistic NN], [Dedupe], [32.484], [19.584], [1.214],
    [Probabilistic NN], [Full], [32.337], [19.239], [1.217],
  ),
  caption: "Summary metrics for the regression task on the Test split."
) <energy_results>
