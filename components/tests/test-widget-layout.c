#define main shadow_link_program_main
#include "../shadow-link-dock.c"
#undef main

int main(void) {
    const GdkRectangle areas[]={{0,47,1024,650},{0,47,1280,680},{0,47,1920,970}};
    for(unsigned a=0;a<G_N_ELEMENTS(areas);a++) {
        GdkRectangle occupied[WIDGET_COUNT],first[4];
        int width=a==2?270:220;
        for(int i=0;i<WIDGET_COUNT;i++) {
            GdkRectangle next;
            g_assert_true(widget_find_space(areas[a],occupied,i,width,width*widget_heights[i]/270,12,&next));
            for(int j=0;j<i;j++)g_assert_false(widget_rect_overlaps(next,occupied[j]));
            occupied[i]=next;
            if(i<4)first[i]=next;
            else g_assert_cmpmem(first,sizeof first,occupied,sizeof first);
        }
    }
    GdkRectangle area={0,0,1024,700},blocked={0,0,800,700},result;
    g_assert_false(widget_find_space(area,&blocked,1,235,150,12,&result));
    g_assert_true(widget_find_space(area,&blocked,1,165,110,12,&result));
    blocked=area;
    g_assert_false(widget_find_space(area,&blocked,1,165,110,12,&result));
    g_print("PASS: eight widgets fit without moving existing rectangles, including smaller screens and crowded desktops.\n");
    return 0;
}
