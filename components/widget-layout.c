typedef struct {
    gboolean positioned, automatic;
    int x, y, width;
} WidgetLayout;

static WidgetLayout widget_layout[WIDGET_COUNT];
static int layout_screen_width, layout_screen_height, layout_scale_percent=100, layout_margin=12;
static gboolean layout_tracks_workarea;
static int layout_workarea_y;
static gboolean layout_started, widget_was_visible[WIDGET_COUNT];
static struct {
    int index, x, y, width, applied_x, applied_y, applied_width;
    double pointer_x, pointer_y;
    gboolean resizing, changed;
} widget_drag = {.index = -1};

static char *widget_layout_path(void)
{
    return g_build_filename(g_get_user_config_dir(), "shadow-link-widget-layout.ini", NULL);
}

static void widget_layout_read(void)
{
    GKeyFile *file=g_key_file_new();char *path=widget_layout_path();
    g_key_file_load_from_file(file,path,G_KEY_FILE_NONE,NULL);
    for(int i=0;i<WIDGET_COUNT;i++) {
        const char *key=widget_keys[i];WidgetLayout *layout=&widget_layout[i];
        layout->positioned=g_key_file_has_key(file,key,"X",NULL)&&g_key_file_has_key(file,key,"Y",NULL);
        layout->automatic=g_key_file_get_boolean(file,key,"AutoPlaced",NULL);
        layout->x=g_key_file_get_integer(file,key,"X",NULL);
        layout->y=g_key_file_get_integer(file,key,"Y",NULL);
        layout->width=CLAMP(g_key_file_get_integer(file,key,"Width",NULL),0,8192);
    }
    layout_screen_width=g_key_file_get_integer(file,"Screen","Width",NULL);
    layout_screen_height=g_key_file_get_integer(file,"Screen","Height",NULL);
    layout_tracks_workarea=g_key_file_has_key(file,"Screen","WorkareaY",NULL);
    layout_workarea_y=g_key_file_get_integer(file,"Screen","WorkareaY",NULL);
    layout_scale_percent=g_key_file_has_key(file,"Screen","ScalePercent",NULL)?
        CLAMP(g_key_file_get_integer(file,"Screen","ScalePercent",NULL),70,120):CLAMP(widget_integer("ScalePercent",100),70,120);
    layout_margin=g_key_file_has_key(file,"Screen","RightMargin",NULL)?
        CLAMP(g_key_file_get_integer(file,"Screen","RightMargin",NULL),0,150):CLAMP(widget_integer("RightMargin",12),0,150);
    if(layout_screen_width<1||layout_screen_height<1) {
        int right=0;gboolean positioned=FALSE;
        for(int i=0;i<WIDGET_COUNT;i++)if(widget_layout[i].positioned){positioned=TRUE;right=MAX(right,widget_layout[i].x+widget_layout[i].width);}
        layout_screen_width=positioned?(right>1280?1920:1280):0;
        layout_screen_height=positioned?(layout_screen_width==1920?1080:800):0;
    }
    g_free(path);g_key_file_unref(file);
}

static void widget_layout_save(void)
{
    GKeyFile *file=g_key_file_new();
    g_key_file_set_integer(file,"Screen","Width",layout_screen_width);
    g_key_file_set_integer(file,"Screen","Height",layout_screen_height);
    g_key_file_set_integer(file,"Screen","ScalePercent",layout_scale_percent);
    g_key_file_set_integer(file,"Screen","RightMargin",layout_margin);
    if(layout_tracks_workarea)g_key_file_set_integer(file,"Screen","WorkareaY",layout_workarea_y);
    for(int i=0;i<WIDGET_COUNT;i++) {
        const char *key=widget_keys[i];const WidgetLayout *layout=&widget_layout[i];
        if(layout->positioned){g_key_file_set_integer(file,key,"X",layout->x);g_key_file_set_integer(file,key,"Y",layout->y);}
        if(layout->width)g_key_file_set_integer(file,key,"Width",layout->width);
        g_key_file_set_boolean(file,key,"AutoPlaced",layout->automatic);
    }
    char *path=widget_layout_path();g_mkdir_with_parents(g_get_user_config_dir(),0700);
    GError *error=NULL;
    if(!g_key_file_save_to_file(file,path,&error)){g_warning("Could not save widget layout: %s",error->message);g_error_free(error);}
    g_free(path);g_key_file_unref(file);
}

static void widget_reference(double *sx,double *sy,double *size)
{
    GdkDisplay *display=gdk_display_get_default();GdkMonitor *monitor=gdk_display_get_primary_monitor(display);
    if(!monitor)monitor=gdk_display_get_monitor(display,0);
    if(!monitor){*sx=*sy=*size=1.;return;}
    GdkRectangle geometry;gdk_monitor_get_geometry(monitor,&geometry);
    *sx=(double)geometry.width/MAX(1,layout_screen_width);
    *sy=(double)geometry.height/MAX(1,layout_screen_height);
    *size=MIN(*sx,*sy)*CLAMP(widget_integer("ScalePercent",100),70,120)/MAX(1.,(double)layout_scale_percent);
}

static void widget_store_geometry(int index,int x,int y,int width,gboolean automatic)
{
    double sx,sy,size;widget_reference(&sx,&sy,&size);
    WidgetLayout *layout=&widget_layout[index];
    layout->positioned=TRUE;layout->automatic=automatic;
    double margin_adjust=automatic?layout_margin*sx-CLAMP(widget_integer("RightMargin",12),0,150):0;
    layout->width=MAX(1,(int)round(width/size));
    layout->x=(int)round((x-margin_adjust-(automatic?layout->width*sx-width:0))/sx);
    layout->y=(int)round(y/sy);
}

static void widget_geometry(int index,GdkMonitor *monitor,int x,int y,int width)
{
    GdkRectangle area;gdk_monitor_get_workarea(monitor,&area);
    int limit=MAX(1,MIN(area.width,area.height*270/widget_heights[index]));
    width=CLAMP(width,1,limit);int height=MAX(1,width*widget_heights[index]/270);
    x=CLAMP(x,area.x,area.x+MAX(0,area.width-width));y=CLAMP(y,area.y,area.y+MAX(0,area.height-height));
    if(widget_drag.index==index){widget_drag.applied_x=x;widget_drag.applied_y=y;widget_drag.applied_width=width;}
    GtkWindow *window=GTK_WINDOW(cardwindows[index]);widget_scale[index]=width/270.;
    if(gtk_widget_get_allocated_width(cards[index])!=width||gtk_widget_get_allocated_height(cards[index])!=height){
        gtk_widget_set_size_request(cards[index],width,height);gtk_window_resize(window,width,height);
    }
    int old_x,old_y;gtk_window_get_position(window,&old_x,&old_y);
    if(old_x!=x||old_y!=y)gtk_window_move(window,x,y);
}

static gboolean widget_rect_overlaps(GdkRectangle a,GdkRectangle b)
{
    const int gap=10;
    return a.x<b.x+b.width+gap&&a.x+a.width+gap>b.x&&a.y<b.y+b.height+gap&&a.y+a.height+gap>b.y;
}

static gboolean widget_find_space(GdkRectangle area,GdkRectangle *occupied,int count,int width,int height,int margin,GdkRectangle *result)
{
    int xs[WIDGET_COUNT*2+2],ys[WIDGET_COUNT+2],nx=0,ny=0;
    xs[nx++]=area.x+area.width-width-margin;xs[nx++]=area.x;
    ys[ny++]=area.y+20;ys[ny++]=area.y;
    for(int i=0;i<count;i++){
        xs[nx++]=occupied[i].x-width-12;xs[nx++]=occupied[i].x+occupied[i].width+12;
        ys[ny++]=occupied[i].y+occupied[i].height+12;
    }
    for(int i=0;i<nx;i++)for(int j=i+1;j<nx;j++)if(xs[j]>xs[i]){int t=xs[i];xs[i]=xs[j];xs[j]=t;}
    for(int i=0;i<ny;i++)for(int j=i+1;j<ny;j++)if(ys[j]<ys[i]){int t=ys[i];ys[i]=ys[j];ys[j]=t;}
    for(int x=0;x<nx;x++)for(int y=0;y<ny;y++){
        GdkRectangle candidate={xs[x],ys[y],width,height};
        if(candidate.x<area.x||candidate.y<area.y||candidate.x+width>area.x+area.width||candidate.y+height>area.y+area.height)continue;
        gboolean free=TRUE;for(int i=0;i<count;i++)if(widget_rect_overlaps(candidate,occupied[i])){free=FALSE;break;}
        if(free){*result=candidate;return TRUE;}
    }
    return FALSE;
}

static void reflow_widgets(void)
{
    GdkDisplay *display=gdk_display_get_default();GdkMonitor *primary=gdk_display_get_primary_monitor(display);
    if(!primary)primary=gdk_display_get_monitor(display,0);if(!primary)return;
    GdkRectangle area,geometry;gdk_monitor_get_workarea(primary,&area);gdk_monitor_get_geometry(primary,&geometry);
    if(layout_screen_width<1||layout_screen_height<1){layout_screen_width=geometry.width;layout_screen_height=geometry.height;}
    double sx,sy,size;widget_reference(&sx,&sy,&size);
    double default_size=CLAMP((area.height-85)/685.,.68,1.6)*CLAMP(widget_integer("ScalePercent",100),70,120)/100.;
    default_size=MIN(default_size,MAX(1,area.height-30)/704.);
    int margin=CLAMP(widget_integer("RightMargin",12),0,150);
    gboolean save=FALSE;
    int workarea_y=(int)round(area.y/sy);
    if(layout_tracks_workarea&&workarea_y!=layout_workarea_y){
        int delta=workarea_y-layout_workarea_y;
        for(int i=0;i<WIDGET_COUNT;i++)if(widget_layout[i].positioned&&widget_layout[i].automatic)widget_layout[i].y+=delta;
        layout_workarea_y=workarea_y;save=TRUE;
    }
    /* Freeze existing automatic slots once; later visibility changes never
       recompute a common stack height or rewrite another widget's layout. */
    if(!layout_started){
        gboolean existing=FALSE;
        for(int i=0;i<WIDGET_COUNT;i++)if(widget_layout[i].positioned)existing=TRUE;
        if(!existing){layout_tracks_workarea=TRUE;layout_workarea_y=workarea_y;}
        int total=0,y=area.y+23;
        for(int i=0;i<WIDGET_COUNT;i++)if(widget_enabled(i))total+=widget_heights[i]+20;
        double legacy_size=MIN(geometry.width/1280.,geometry.height/800.)*220./270.*CLAMP(widget_integer("ScalePercent",100),70,120)/100.;
        if(total)legacy_size=MIN(legacy_size,MAX(1,area.height-30)/(double)total);
        for(int i=0;i<WIDGET_COUNT;i++)if(widget_enabled(i)){
            if(!widget_layout[i].positioned){int width=widget_layout[i].width>0?widget_layout[i].width:MAX(1,(int)(270*legacy_size));widget_store_geometry(i,area.x+area.width-width-margin,y,width,TRUE);save=TRUE;}
            int actual_width=MAX(1,(int)round(widget_layout[i].width*size));
            y+=MAX(1,actual_width*widget_heights[i]/270)+16;widget_was_visible[i]=TRUE;
        }
        layout_started=TRUE;
    }
    GdkRectangle rects[WIDGET_COUNT];gboolean visible[WIDGET_COUNT];
    for(int i=0;i<WIDGET_COUNT;i++){
        visible[i]=widget_enabled(i);
        WidgetLayout *layout=&widget_layout[i];
        int width=layout->width>0?MAX(1,(int)round(layout->width*size)):MAX(165,(int)(270*default_size));
        width=MIN(width,MIN(area.width,area.height*270/widget_heights[i]));
        int x=(int)round(layout->x*sx),y=(int)round(layout->y*sy);
        if(layout->automatic)x+=(int)round(layout->width*sx-width+layout_margin*sx-margin);
        rects[i]=(GdkRectangle){CLAMP(x,area.x,area.x+MAX(0,area.width-width)),CLAMP(y,area.y,area.y+MAX(0,area.height-width*widget_heights[i]/270)),width,MAX(1,width*widget_heights[i]/270)};
    }
    /* Keep existing visible rectangles fixed. Only a new/returning card
       searches for a free slot; extra cards use another column. */
    for(int i=0;i<WIDGET_COUNT;i++){
        if(!visible[i]){if(cardwindows[i])gtk_widget_hide(cardwindows[i]);widget_was_visible[i]=FALSE;continue;}
        if(!cardwindows[i]||i==widget_drag.index)continue;
        gboolean place=!widget_layout[i].positioned;
        GdkRectangle occupied[WIDGET_COUNT];int count=0;
        for(int j=0;j<WIDGET_COUNT;j++)if(j!=i&&visible[j]&&widget_layout[j].positioned&&(widget_was_visible[j]||j<i)){
            occupied[count++]=rects[j];if(!widget_was_visible[i]&&widget_rect_overlaps(rects[i],rects[j]))place=TRUE;
        }
        if(place){
            GdkRectangle found;int width=rects[i].width;gboolean fitted=FALSE;
            while(width>=165){if(widget_find_space(area,occupied,count,width,MAX(1,width*widget_heights[i]/270),margin,&found)){fitted=TRUE;break;}width-=16;}
            if(!fitted){width=MIN(rects[i].width,area.width);found=(GdkRectangle){area.x+MIN(i*18,MAX(0,area.width-width)),area.y+MIN(i*18,MAX(0,area.height-width*widget_heights[i]/270)),width,MAX(1,width*widget_heights[i]/270)};}
            rects[i]=found;widget_store_geometry(i,found.x,found.y,found.width,TRUE);save=TRUE;
        }
        GdkMonitor *monitor=gdk_display_get_monitor_at_point(display,rects[i].x,rects[i].y);
        widget_geometry(i,monitor?monitor:primary,rects[i].x,rects[i].y,rects[i].width);
        gtk_widget_show(cardwindows[i]);widget_was_visible[i]=TRUE;
    }
    if(save)widget_layout_save();
}

static void widget_reset_layout(GtkMenuItem *item, gpointer data)
{
    (void)item;
    widget_layout[GPOINTER_TO_INT(data)] = (WidgetLayout){0};
    widget_layout_save();
    reflow_widgets();
}

static void widget_open_preferences(GtkMenuItem *item, gpointer data)
{
    (void)item;
    (void)data;
    g_spawn_command_line_async("shadowrealm-os-desktop widget-settings", NULL);
}

static gboolean widget_resize_hit(GtkWidget *card, double x, double y)
{
    return x >= gtk_widget_get_allocated_width(card) - 23 &&
           y >= gtk_widget_get_allocated_height(card) - 23;
}

static gboolean widget_button_press(GtkWidget *card, GdkEventButton *event, gpointer data)
{
    int index = GPOINTER_TO_INT(data);
    if (event->button == 3) {
        GtkWidget *menu = gtk_menu_new();
        gtk_menu_attach_to_widget(GTK_MENU(menu), card, NULL);
        GtkWidget *reset = gtk_menu_item_new_with_label("Reset position and size");
        GtkWidget *settings = gtk_menu_item_new_with_label("Widget settings");
        gtk_menu_shell_append(GTK_MENU_SHELL(menu), reset);
        gtk_menu_shell_append(GTK_MENU_SHELL(menu), settings);
        g_signal_connect(reset, "activate", G_CALLBACK(widget_reset_layout), data);
        g_signal_connect(settings, "activate", G_CALLBACK(widget_open_preferences), NULL);
        g_signal_connect_swapped(menu, "selection-done", G_CALLBACK(gtk_widget_destroy), menu);
        gtk_widget_show_all(menu);
        gtk_menu_popup_at_pointer(GTK_MENU(menu), (GdkEvent *)event);
        return TRUE;
    }
    if (event->button != 1 || event->type != GDK_BUTTON_PRESS || widget_drag.index >= 0)
        return FALSE;
    gboolean resize = widget_resize_hit(card, event->x, event->y);
    if (!resize && event->y > 38 * widget_scale[index]) {
        if (index != WIDGET_NOTES)
            return FALSE;
        edit_widget_notes();
        return TRUE;
    }
    widget_drag.index = index;
    gtk_window_get_position(GTK_WINDOW(cardwindows[index]), &widget_drag.x, &widget_drag.y);
    widget_drag.width = gtk_widget_get_allocated_width(card);
    widget_drag.pointer_x = event->x_root;
    widget_drag.pointer_y = event->y_root;
    widget_drag.resizing = resize;
    widget_drag.changed = FALSE;
    return TRUE;
}

static gboolean widget_motion(GtkWidget *card, GdkEventMotion *event, gpointer data)
{
    int index = GPOINTER_TO_INT(data);
    if (widget_drag.index != index) {
        const char *name = widget_resize_hit(card, event->x, event->y) ? "nwse-resize" :
                           event->y <= 38 * widget_scale[index] ? "move" :
                           index == WIDGET_NOTES ? "pointer" : NULL;
        GdkCursor *cursor = name ? gdk_cursor_new_from_name(gtk_widget_get_display(card), name) : NULL;
        gdk_window_set_cursor(gtk_widget_get_window(card), cursor);
        g_clear_object(&cursor);
        return FALSE;
    }
    int dx = (int)(event->x_root - widget_drag.pointer_x);
    int dy = (int)(event->y_root - widget_drag.pointer_y);
    if (!widget_drag.changed && ABS(dx) < 3 && ABS(dy) < 3)
        return TRUE;
    GdkDisplay *display = gtk_widget_get_display(card);
    GdkMonitor *monitor = gdk_display_get_monitor_at_point(display, event->x_root, event->y_root);
    int x = widget_drag.x, y = widget_drag.y, width = widget_drag.width;
    if (widget_drag.resizing) {
        int vertical = dy * 270 / widget_heights[index];
        int delta = ABS(dx) >= ABS(vertical) ? dx : vertical;
        width = CLAMP(widget_drag.width + delta, 165, 540);
        monitor = gdk_display_get_monitor_at_point(display, x, y);
    } else {
        x += dx;
        y += dy;
    }
    if (monitor) {
        widget_geometry(index, monitor, x, y, width);
        widget_drag.changed = TRUE;
    }
    return TRUE;
}

static gboolean widget_button_release(GtkWidget *card, GdkEventButton *event, gpointer data)
{
    int index = GPOINTER_TO_INT(data);
    if (event->button != 1 || widget_drag.index != index)
        return FALSE;
    if (widget_drag.changed) {
        WidgetLayout *layout = &widget_layout[index];
        (void)layout;
        widget_store_geometry(index, widget_drag.applied_x, widget_drag.applied_y, widget_drag.applied_width, FALSE);
        widget_layout_save();
    }
    widget_drag.index = -1;
    return TRUE;
}

static gboolean widget_grab_broken(GtkWidget *card, GdkEventGrabBroken *event, gpointer data)
{
    (void)card;
    (void)event;
    if (widget_drag.index == GPOINTER_TO_INT(data)) {
        widget_drag.index = -1;
        reflow_widgets();
    }
    return FALSE;
}

static void widget_input(GtkWidget *card, int index)
{
    gpointer data = GINT_TO_POINTER(index);
    gtk_widget_add_events(card, GDK_BUTTON_PRESS_MASK | GDK_BUTTON_RELEASE_MASK |
                                 GDK_POINTER_MOTION_MASK);
    gtk_widget_set_tooltip_text(card, index == WIDGET_NOTES ?
        "Click to edit notes. Drag the header to move or the corner to resize." :
        "Drag the header to move or the bottom-right corner to resize.");
    g_signal_connect(card, "button-press-event", G_CALLBACK(widget_button_press), data);
    g_signal_connect(card, "button-release-event", G_CALLBACK(widget_button_release), data);
    g_signal_connect(card, "motion-notify-event", G_CALLBACK(widget_motion), data);
    g_signal_connect(card, "grab-broken-event", G_CALLBACK(widget_grab_broken), data);
}
