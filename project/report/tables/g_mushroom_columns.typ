#set table(
  fill: (x,y) =>
    if x == 0 or y == 0 {gray.lighten(65%)}
)

#figure(
  table(
    columns: (auto, auto, 1fr),
    table.header(
      [*Variable*],
      [*Data Type*],
      [*Description*]
    ),
    [poisonous], [Boolean], [Whether the mushroom is poisonous.],
    [bruises], [Boolean], [Whether the mushroom has bruises.],
    [spore_print_color], [Categorical], [Spore print color. Five levels: brown, black, white, chocolate, and other.],
    [gill_spacing_crowded], [Boolean], [Whether the gills are crowded.],
    [gill_size_narrow], [Boolean], [Whether the gills are narrow.],
    [stalk_shape_tapered], [Boolean], [Whether the stalk has a tapered shape.],
    [has_odor], [Boolean], [Whether the mushroom has an odor.],
    [gill_color_buff], [Boolean], [Whether the gills have a buff coloration.]
  ),
  caption: "Processed mushroom dataset used for modeling."
) <mushroom_data>