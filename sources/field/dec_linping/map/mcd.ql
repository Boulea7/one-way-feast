[out:json][timeout:80];
(
  way[highway~"^(motorway|trunk)$"](30.24,119.46,31.05,121.12);
  way[waterway~"^(river|canal)$"](30.24,119.46,31.05,121.12);
  way[railway=rail][usage=main](30.24,119.46,31.05,121.12);
);
out geom(30.24,119.46,31.05,121.12);
