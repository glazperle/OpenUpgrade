# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

# colors offered by the v19 floor plan, drawn with an opacity of 0.75
_floor_colors = (
    "white",
    "red",
    "green",
    "blue",
    "orange",
    "yellow",
    "purple",
    "grey",
    "lightGrey",
    "turquoise",
)


def restaurant_table_floor_plan_layout(env):
    """
    The position, size, shape and color of a table are stored in
    floor_plan_layout now. v19 drew round tables with fully rounded corners,
    so they become circles, or ovals when width and height differ
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE restaurant_table
        SET floor_plan_layout=jsonb_strip_nulls(
            jsonb_build_object(
                'left', round(COALESCE(position_h, 0))::integer,
                'top', round(COALESCE(position_v, 0))::integer,
                'width', round(width)::integer,
                'height', round(height)::integer,
                'shape', CASE
                    WHEN shape='round' AND width IS NOT DISTINCT FROM height
                        THEN 'circle'
                    WHEN shape='round' THEN 'oval'
                    WHEN width IS NOT DISTINCT FROM height THEN 'square'
                    ELSE 'rect'
                END,
                'color', NULLIF(color, '')
            )
        )
        WHERE floor_plan_layout IS NULL
        """,
    )


def restaurant_table_parent_side(env):
    """
    v19 placed a linked table on the side of its parent where it was, and
    called the side by the parent's position: 'left' for a table right of its
    parent. v20 calls it by the table's position and places a 'left' table left
    of its parent. Store the side in the v20 meaning, otherwise v20 computes it
    from the positions with the v19 meaning and moves the table to the other
    side of its parent
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE restaurant_table child
        SET parent_side=CASE
            WHEN abs(COALESCE(child.position_h, 0) - COALESCE(parent.position_h, 0))
                > abs(COALESCE(child.position_v, 0) - COALESCE(parent.position_v, 0))
            THEN CASE
                WHEN COALESCE(child.position_h, 0) < COALESCE(parent.position_h, 0)
                    THEN 'left'
                ELSE 'right'
            END
            WHEN COALESCE(child.position_v, 0) > COALESCE(parent.position_v, 0)
                THEN 'bottom'
            ELSE 'top'
        END
        FROM restaurant_table parent
        WHERE parent.id=child.parent_id AND child.parent_side IS NULL
        """,
    )


def restaurant_floor_floor_plan_layout(env):
    """
    The background of a floor is stored in floor_plan_layout now:
    - the color, a key of the v19 palette that v19 drew with an opacity of 0.75,
      the same in v20 (other values, like the one of duplicated floors, were not
      drawn by v19 and are dropped);
    - the image, an attachment of the floor that isn't bound to a field. Reuse
      the attachment of floor_background_image, the image v19 showed. v20
      completes its size when the floor is shown.
    """
    openupgrade.logged_query(
        env.cr,
        """
        CREATE TEMPORARY TABLE ou_restaurant_floor_image ON COMMIT DROP AS
        SELECT DISTINCT ON (res_id) id, res_id, name
        FROM ir_attachment
        WHERE res_model='restaurant.floor'
            AND res_field='floor_background_image'
            AND res_id IS NOT NULL
        ORDER BY res_id, id DESC
        """,
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE ir_attachment ia
        SET res_field=NULL
        FROM ou_restaurant_floor_image img
        JOIN restaurant_floor rf ON rf.id=img.res_id
        WHERE ia.id=img.id AND rf.floor_plan_layout IS NULL
        """,
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE restaurant_floor rf
        SET floor_plan_layout=NULLIF(
            jsonb_strip_nulls(
                jsonb_build_object(
                    'bgColor', color.key,
                    'bgColorOpacity',
                    CASE WHEN color.key!='white' THEN 0.75 END,
                    'bgImage',
                    CASE WHEN img.id IS NOT NULL THEN jsonb_build_object(
                        'id', img.id,
                        'url', '/web/image/' || img.id,
                        'name', img.name
                    ) END
                )
            ),
            '{}'::jsonb
        )
        FROM restaurant_floor f
        LEFT JOIN ou_restaurant_floor_image img ON img.res_id=f.id
        LEFT JOIN unnest(%s::varchar[]) color(key) ON color.key=f.background_color
        WHERE rf.id=f.id AND rf.floor_plan_layout IS NULL
        """,
        (list(_floor_colors),),
    )


@openupgrade.migrate()
def migrate(env, version):
    restaurant_table_floor_plan_layout(env)
    restaurant_table_parent_side(env)
    restaurant_floor_floor_plan_layout(env)
