#set table(
  // gutter: 0.3em,
  fill: (x,y) =>
    if x == 0 or y == 0 {gray.lighten(65%)}
)
#set text(size: 10pt)

#figure(
  table(
      columns: (auto, auto, auto, auto),
      table.header([*Variable*], [*Purpose*], [*Data Type*], [*Description*]),
      [EuiWN], [Response], [Numeric], [Weather normalized electricity usage per square foot. Units: (kBtu/sf)],
      [Year], [Predictor], [Integer], [Year data was collected, ranges from 2015 - 2025],
      [BuildingType], [Predictor], [Categorical], [5 categories. Multifamily, hospital, etc.],
      [BuildingAge], [Predictor], [Integer], [Age of the building.],
      [HasMultipleBuildings], [Predictor], [Boolean], [If the property has multiple buildings.],
      [HasMultipleFloors], [Predictor], [Boolean], [If the property has multiple floors.]
  ),
  caption: "Processed dataset used for modeling."
) <energy_data>