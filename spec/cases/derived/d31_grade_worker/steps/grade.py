def generate(step):
    route = {"cost": "= 1", "elevation": "= f('height')", "max_grade": 0.75, "rise_cost": 2}
    found = step.route(route, [[(0, 4000), (2000, 4000)]], view="head")
    step.out.feature("course", path=found.points(0))
    step.info("cost", "step.find", "cost over the chosen edges", "none needed",
              data={"cost": float(found["cost"][0])}, explain="Sum of horizontal and vertical costs.")
