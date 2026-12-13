# A single giant tree

An open-grown broadleaf seen first in silhouette, then from eye level under a raised root. The tree stands 52 m above the ground and spans 66 m. The crown starts about 15 m up. The root opening has at least 2 m of headroom across a 2.5 m wide strip.

![A single spreading tree in an open landscape](../../../docs/reports/vegetation-giant-tree.jpg)

[View from the roots](../../../docs/reports/vegetation-giant-roots.jpg) · [View inside the crown](../../../docs/reports/vegetation-giant-canopy.jpg)

## Open the scene

From the Via root with Python 3.13 and Godot 4.7:

```sh
python3.13 examples/vegetation/giant_tree/run.py
```

Press **1** for the whole tree, **2** for the root opening and **3** for the leaves. Drag with the left mouse button to orbit and use the wheel to move closer. Set `GODOT_BIN` to select a Godot executable. To save the fixed views, pass an absolute output directory:

```sh
python3.13 examples/vegetation/giant_tree/run.py -- --capture=/tmp/via-giant-tree
```

## Shape and materials

In [model.py](model.py), the trunk, main limbs and exposed roots have authored paths in metres. The smaller branches follow seeded rules. The crown reuses four sets of twigs and leaf sprays at their own physical scale. Growing the distance between major limbs preserves small leaves and open sky between clusters. The stock broadleaf wood, natural oak bark and masked leaf atlas supply the surfaces. The example builds a self-contained GLB on launch.

The spreading canopy of Charleston’s [Angel Oak](https://www.charleston-sc.gov/153/Angel-Oak) and the exposed roots of Santa Barbara’s [Moreton Bay fig](https://sbparksandrec.santabarbaraca.gov/sites/default/files/documents/Parks%20%26%20Recreation/Urban%20Forestry/Historic%20and%20Specimen%20Trees.pdf) are visual references. The silhouette and root passage are designed for this fictional specimen.

The GLB shares four twig-and-leaf meshes across 656 positions. There are about 126,000 unique triangles and 661,000 after counting the instances, before any importer optimizations. The three views show the render geometry at full detail. Root and trunk skins overlap at their junctions. At close range the leaf clusters reveal their flat cards. This visual example does not provide player collision or an authored gameplay LOD policy.
