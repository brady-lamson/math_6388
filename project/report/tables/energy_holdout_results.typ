#set table(
  fill: (x,y) =>
    if x == 0 or y == 0 {gray.lighten(65%)}
)

#figure(
  table(
    columns: 5,
    align: center,[*Model*], [*Training*], [*RMSE*], [*MAE*], [*NLL*],

    [Linear Regression], [Dedupe], [35.470], [19.022], [—],
    [Linear Regression], [Full], [35.651], [19.009], [—],
    [Point NN], [Dedupe], [35.395], [18.631], [—],
    [Point NN], [Full], [34.528], [19.052], [—],
    [Probabilistic NN], [Dedupe], [34.105], [19.913], [1.197],
    [Probabilistic NN], [Full], [34.120], [19.628], [1.183]
  ),
  caption: "Summary metrics for the regression task on the holdout set."
) <energy_holdout_results>
