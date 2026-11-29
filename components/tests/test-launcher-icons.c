/* Run in a graphical test session with a disposable XDG_CACHE_HOME. */
#define main shadow_link_program_main
#include "../shadow-link-dock.c"
#undef main

int main(int argc,char **argv){
 gtk_init(&argc,&argv);
 menu_preferences=g_key_file_new();
 const char *themes[]={"Neon","White-Silver-Gold","RedBlack","Woodland","Hacker","BlackBlue","BlackWhite","Professional","PurpleBlack","ProfessionalOcean","ProfessionalGraphite","ProfessionalPlum",NULL};
 const char *names[]={"Appearance","Shadow Shield","Shadow Control Center","Terminal","Files","Shadow Network","Shadow Audio","Shadow Bluetooth","Shadow Widgets","Software & Updates","Display settings","Trash",NULL};
 for(int t=0;themes[t];t++){
  char *theme=g_strconcat("ShadowRealm-OS-",themes[t],NULL);
  g_object_set(gtk_settings_get_default(),"gtk-icon-theme-name",theme,NULL);
  while(gtk_events_pending())gtk_main_iteration();
  for(int n=0;names[n];n++){
   App app={.name=(char*)names[n],.command="true --preserve-arguments",.category="Settings"};
   char *expected=builtin_icon_name(&app);
   g_assert_cmpstr(expected,!=,"application-x-executable");
   GtkWidget *widget=shadow_menu_icon(&app);const char *menu_name=NULL;GtkIconSize size;
   gtk_image_get_icon_name(GTK_IMAGE(widget),&menu_name,&size);
   g_assert_cmpstr(menu_name,==,expected);
   char *path=launcher_file(&app);g_assert_nonnull(path);
   GKeyFile *entry=g_key_file_new();g_assert_true(g_key_file_load_from_file(entry,path,G_KEY_FILE_NONE,NULL));
   char *actual=g_key_file_get_string(entry,"Desktop Entry","Icon",NULL);
   char *exec=g_key_file_get_string(entry,"Desktop Entry","Exec",NULL);
   g_assert_cmpstr(actual,==,expected);g_assert_cmpstr(exec,==,app.command);
   g_assert_true(gtk_icon_theme_has_icon(gtk_icon_theme_get_default(),actual));
   g_free(actual);g_free(exec);g_key_file_unref(entry);g_free(path);g_free(expected);gtk_widget_destroy(widget);
  }
  const char *window_roles[][2]={{"Shadow Widgets","widgets"},{"SHADOW CALENDAR","calendar"},{"SHADOW CLOCK","clock"},{"SHADOW CALCULATOR","calculator"},{"SHADOW NETWORK","network"},{"SHADOW AUDIO","audio"},{"SHADOW BLUETOOTH","bluetooth"},{"SHADOW SHIELD","shield"},{"Shadow Control Center","control-center"}};
  for(guint n=0;n<G_N_ELEMENTS(window_roles);n++){
   GtkWidget *body=NULL,*window=page(window_roles[n][0],"Window icon regression check",&body);
   char *expected=g_strconcat("shadowrealm-os-app-",window_roles[n][1],NULL);
   g_assert_cmpstr(gtk_window_get_icon_name(GTK_WINDOW(window)),==,expected);
   g_assert_true(gtk_icon_theme_has_icon(gtk_icon_theme_get_default(),expected));
   g_signal_handlers_disconnect_by_func(window,G_CALLBACK(gtk_main_quit),NULL);
   gtk_widget_destroy(window);g_free(expected);
  }
  int installed=0,native=0;GList *applications=g_app_info_get_all();
  for(GList *item=applications;item;item=item->next){
   GAppInfo *info=item->data;
   if(!g_app_info_should_show(info)||!G_IS_DESKTOP_APP_INFO(info))continue;
   const char *original=g_desktop_app_info_get_filename(G_DESKTOP_APP_INFO(info));
   if(!original)continue;
   App app={.name=(char*)g_app_info_get_display_name(info),.command=(char*)g_app_info_get_commandline(info),.category="All applications",.info=info};
   char *expected=exported_menu_icon(&app),*path=launcher_file(&app);g_assert_nonnull(path);
   GKeyFile *before=g_key_file_new(),*after=g_key_file_new();
   g_assert_true(g_key_file_load_from_file(before,original,G_KEY_FILE_NONE,NULL));
   g_assert_true(g_key_file_load_from_file(after,path,G_KEY_FILE_NONE,NULL));
   char *old_exec=g_key_file_get_string(before,"Desktop Entry","Exec",NULL),*new_exec=g_key_file_get_string(after,"Desktop Entry","Exec",NULL);
   char *actual=g_key_file_get_string(after,"Desktop Entry","Icon",NULL);
   g_assert_cmpstr(old_exec,==,new_exec);
   if(expected){g_assert_cmpstr(actual,==,expected);g_assert_true(gtk_icon_theme_has_icon(gtk_icon_theme_get_default(),actual));installed++;}
   else{char *old_icon=g_key_file_get_string(before,"Desktop Entry","Icon",NULL);g_assert_cmpstr(actual,==,old_icon);g_free(old_icon);native++;}
   g_free(expected);g_free(path);g_free(old_exec);g_free(new_exec);g_free(actual);g_key_file_unref(before);g_key_file_unref(after);
  }
  g_list_free_full(applications,g_object_unref);
  g_print("PASS %s: twelve built-ins and %d installed menu/export icons; %d native fallbacks preserved\n",theme,installed,native);g_free(theme);
 }
 return 0;
}
