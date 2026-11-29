#ifndef SHADOW_WINDOW_BOUNDS_H
#define SHADOW_WINDOW_BOUNDS_H
#include <gtk/gtk.h>
typedef struct { GtkWindow *window; GdkRectangle area; gboolean seen; } ShadowWindowBounds;
static gboolean shadow_window_fit_tick(gpointer data)
{
    ShadowWindowBounds *state=data;
    GtkWidget *widget=GTK_WIDGET(state->window);
    if (!gtk_widget_get_realized(widget)) return G_SOURCE_CONTINUE;
    GdkWindow *native=gtk_widget_get_window(widget);
    if (gdk_window_get_state(native)&(GDK_WINDOW_STATE_MAXIMIZED|GDK_WINDOW_STATE_FULLSCREEN)) return G_SOURCE_CONTINUE;
    GdkMonitor *monitor=gdk_display_get_monitor_at_window(gtk_widget_get_display(widget),native);
    if (!monitor) return G_SOURCE_CONTINUE;
    GdkRectangle area;gdk_monitor_get_workarea(monitor,&area);
    gboolean changed=!state->seen||!gdk_rectangle_equal(&state->area,&area);
    state->area=area;state->seen=TRUE;
    int width,height,x,y;gtk_window_get_size(state->window,&width,&height);
    GdkRectangle frame;gdk_window_get_frame_extents(native,&frame);
    int extra_width=MAX(0,frame.width-width),extra_height=MAX(0,frame.height-height);
    int fitted_width=MIN(width,MAX(320,area.width-MAX(32,extra_width+16)));
    int fitted_height=MIN(height,MAX(240,area.height-MAX(48,extra_height+16)));
    if (fitted_width!=width||fitted_height!=height) {
        gtk_window_resize(state->window,fitted_width,fitted_height);changed=TRUE;
    }
    if (changed) {
        gtk_window_get_position(state->window,&x,&y);
        int fitted_x=CLAMP(x,area.x,area.x+MAX(0,area.width-fitted_width-extra_width));
        int fitted_y=CLAMP(y,area.y,area.y+MAX(0,area.height-fitted_height-extra_height));
        if (fitted_x!=x||fitted_y!=y) gtk_window_move(state->window,fitted_x,fitted_y);
    }
    return G_SOURCE_CONTINUE;
}
static void shadow_window_fit_stop(GtkWidget *widget,gpointer source)
{
    (void)widget;g_source_remove(GPOINTER_TO_UINT(source));
}
static void shadow_window_fit(GtkWindow *window)
{
    ShadowWindowBounds *state=g_new0(ShadowWindowBounds,1);state->window=window;
    guint source=g_timeout_add_seconds_full(G_PRIORITY_DEFAULT,1,shadow_window_fit_tick,state,g_free);
    g_signal_connect(window,"destroy",G_CALLBACK(shadow_window_fit_stop),GUINT_TO_POINTER(source));
}
#endif
