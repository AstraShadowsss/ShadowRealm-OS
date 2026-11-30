#include <gtk/gtk.h>
#include <glib/gstdio.h>

static GdkRectangle startup_area={0,0,1280,800};
static void startup_workarea(GdkMonitor *monitor,GdkRectangle *area)
{
    (void)monitor;
    *area=startup_area;
}
#define gdk_monitor_get_workarea startup_workarea
#define main shadow_link_program_main
#undef _DEFAULT_SOURCE
#include "../shadow-link-dock.c"
#undef main

int main(int argc,char **argv)
{
    char *temporary=g_dir_make_tmp("shadow-widget-startup-XXXXXX",NULL);
    g_assert_nonnull(temporary);
    g_setenv("XDG_CONFIG_HOME",temporary,TRUE);
    g_assert_true(gtk_init_check(&argc,&argv));
    widget_config=g_key_file_new();
    reflow_widgets();
    g_assert_true(layout_tracks_workarea);
    g_assert_cmpint(widget_layout[0].y,==,23);

    /* The panel reserves its space after widgets have already started. */
    startup_area=(GdkRectangle){0,46,1280,678};
    reflow_widgets();
    g_assert_cmpint(widget_layout[0].y,==,69);
    for(int i=1;i<4;i++){
        int previous_bottom=widget_layout[i-1].y+widget_layout[i-1].width*widget_heights[i-1]/270;
        g_assert_cmpint(widget_layout[i].y-previous_bottom,==,16);
    }
    WidgetLayout saved[4];memcpy(saved,widget_layout,sizeof saved);
    reflow_widgets();
    g_assert_cmpmem(saved,sizeof saved,widget_layout,sizeof saved);

    /* A manually moved card stays where its owner put it. */
    widget_layout[2].automatic=FALSE;widget_layout[2].y=400;
    startup_area.y=60;startup_area.height=664;
    reflow_widgets();
    g_assert_cmpint(widget_layout[0].y,==,83);
    g_assert_cmpint(widget_layout[2].y,==,400);
    widget_layout_save();widget_layout_read();
    g_assert_true(layout_tracks_workarea);
    g_assert_cmpint(layout_workarea_y,==,60);

    /* Older saved layouts have no origin metadata; preserve their positions. */
    layout_tracks_workarea=FALSE;memcpy(saved,widget_layout,sizeof saved);
    startup_area.y=46;startup_area.height=678;
    reflow_widgets();
    g_assert_cmpmem(saved,sizeof saved,widget_layout,sizeof saved);
    char *path=widget_layout_path();g_remove(path);g_free(path);g_rmdir(temporary);g_free(temporary);
    g_print("PASS: late panel startup retains equal gaps, repeated layout is stable, manual and legacy positions are preserved.\n");
    return 0;
}
