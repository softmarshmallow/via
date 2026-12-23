# A3 · Glass in the light

[Research plan](plan.md) · [Glass optics](foundations.md#glass) · [Glass in a viewer](workflows.md#glass-in-a-viewer)

*The photographs are linked at their sources. The side-by-side reference sheets remain in the local study.*

**Material study for visual review · 2026-12-17.** Which details will an
artist keep if they move the glass from an ornate vessel to a plain bottle?

Read each row from left to right. The first image is a public domain
photograph from The Metropolitan Museum of Art. The middle is a Blender
study of that vessel. The last puts the same finish on a plain bottle.
The photographs guide the modelling and colour choices. The shaders use
no photographs.

## Clear and aquamarine

**[Pressed decanter, 1840–50](https://www.metmuseum.org/art/collection/search/3082).**
The dark vertical marks follow the facets and disappear on the round
bottle. The model makes the facets more prominent than the photograph.
Clear glass is an interpretation of a monochrome reference.

**[Scroll flask, 1840–50](https://www.metmuseum.org/art/collection/search/610).**
The aqua colour survives the change of shape. The little pools of deep
colour around the raised scrolls disappear. The model has a darker foot
and more sharply defined ornament than the original.

## Amber and peachblow

**[Amber bottle, 1850–1900](https://www.metmuseum.org/art/collection/search/611).**
The gold centre and darker rim carry over well. The fish scales are smaller
and more regular in the study. Moving to the plain bottle removes those
highlights while keeping the darker lip.

**[Peachblow vase, about 1886](https://www.metmuseum.org/art/collection/search/9337).**
The Met describes coloured glass over white opal glass. Here a white
inner surface sits behind an outer colour gradient. The transition from
gold to ruby follows relative height, so it moves with the proportions of
the vessel. The rendered base looks paler and the red transition softer.

## One bottle

The camera, lights and geometry stay fixed. Each empty bottle stands
144 mm tall. Its straight wall is 2.5 mm thick and the centre of its
base is 4 mm thick. Look at the studio background through the middle
of each bottle. The white inner surface blocks that view in the fourth.

## Looking through glass

![Lines behind clear, frosted, aquamarine, amber and white-lined glass](../reports/appearance/glass-stripes.webp)

Follow the orange stripe into the neck. **Refraction (굴절)** bends its
outline in clear glass. For the frosted control, only the outside
roughness changes, from 0.024 to 0.33. The orange stripe spreads out and
the thin lines almost disappear. The aquamarine surface breaks the lines
into ripples. Frosting is an extra control without a museum reference.

## Changing the base

![Amber surface tint and coloured glass with 4 mm and 15 mm bases](../reports/appearance/glass-base.webp)

Raise the inside floor by 11 mm and leave the outside alone. Compare the
two pictures **within each pair**. Both materials bend light. The first
pair applies a fixed tint at each surface. In the second, **absorption
(흡수)** removes more light as it travels farther through the glass.

At 4 mm both treatments give the bottle a gold body. At 15 mm the surface
tint leaves a bright line around the foot. The absorbing glass produces a
deep brown band. A simple tint works for the broad colour in this view.
The darker band is a reason to model the inside when the foot matters.

## What the comparison can tell us

The artist chose the tint, ripples, roughness and lining. The hollow
walls, rounded lips, relief and solid bases give light different paths.
Blender 5.3 Cycles renders the reflections and transmission. The common
refractive index (굴절률) of 1.515 and colours are study settings.

The museum catalogue heights guide the models. Wall depths, details and
camera angles are estimates. The photographs have different lighting.
The 750 × 1,000 renders use 48 samples per pixel, denoising, soft lights
and reflection cards. Shadow transmission is simplified and the studio
omits focused light patterns on the table. This study leaves export,
game lighting and play distance untested.
