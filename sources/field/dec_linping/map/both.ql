[out:json][timeout:80];
(
  way[highway~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified)$"](30.402,120.262,30.47,120.396);
  way[waterway~"^(river|canal|stream)$"](30.402,120.262,30.47,120.396);
  way[natural=water](30.402,120.262,30.47,120.396);
  way[leisure=park](30.402,120.262,30.47,120.396);
);
out geom(30.402,120.262,30.47,120.396);
