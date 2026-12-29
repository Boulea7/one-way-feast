[out:json][timeout:65];(
way(11.928,121.885,12.013,121.970)["natural"="coastline"];
way(11.950,121.908,11.978,121.947)["natural"~"^(water|beach|wetland|wood|scrub|sand)$"];
way(11.950,121.908,11.978,121.947)["landuse"~"^(forest|grass|recreation_ground|village_green)$"];
way(11.950,121.908,11.978,121.947)["leisure"~"^(park|garden|pitch)$"];
way(11.950,121.908,11.978,121.947)["highway"];
way(11.954,121.917,11.968,121.937)["building"];
way(11.954,121.917,11.968,121.937)["leisure"="swimming_pool"];
);out geom;
