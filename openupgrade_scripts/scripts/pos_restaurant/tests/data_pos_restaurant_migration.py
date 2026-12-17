env = locals().get("env")
image = (
    "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGNkaPjPwMDAxMDAwMDAAAARHwG"
    "DXcgNqQAAAABJRU5ErkJggg=="
)
floors = env["restaurant.floor"].create(
    [
        {
            "name": "OU20 pos_restaurant colored",
            "background_color": "green",
            "floor_background_image": image,
        },
        {
            "name": "OU20 pos_restaurant plain",
            "background_color": "#ACADAD",
            "background_image": image,
        },
    ]
)
tables = env["restaurant.table"].create(
    [
        {
            "floor_id": floors[0].id,
            "table_number": 1,
            "shape": "square",
            "position_h": 100.4,
            "position_v": 50.6,
            "width": 80,
            "height": 80,
            "color": "#ff0000",
        },
        {
            "floor_id": floors[0].id,
            "table_number": 2,
            "shape": "square",
            "position_h": 200,
            "position_v": 50,
            "width": 160,
            "height": 80,
        },
        {
            "floor_id": floors[0].id,
            "table_number": 3,
            "shape": "round",
            "position_h": 300,
            "position_v": 150,
            "width": 90,
            "height": 90,
            "color": "rgb(53,211,116)",
        },
        {
            "floor_id": floors[0].id,
            "table_number": 4,
            "shape": "round",
            "position_h": 400,
            "position_v": 150,
            "width": 120,
            "height": 70,
        },
        {
            "floor_id": floors[0].id,
            "table_number": 5,
            "shape": "square",
            "position_h": 310,
            "position_v": 300,
            "width": 80,
            "height": 80,
        },
    ]
)
# linked tables: table 2 right of table 1, table 1 left of table 3, table 4 right
# of table 3, table 5 below table 3
tables[1].parent_id = tables[0]
tables[0].parent_id = tables[2]
tables[3].parent_id = tables[2]
tables[4].parent_id = tables[2]
env.cr.commit()
