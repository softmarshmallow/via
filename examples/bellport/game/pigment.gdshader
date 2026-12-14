shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D ways : filter_linear, repeat_disable;
uniform bool street = false;
varying vec3 p;
varying vec3 n;
varying vec4 paint;
varying vec3 local;
varying vec3 facing;

float hash(vec2 p0) {
    vec3 p3 = fract(vec3(p0.xyx)*vec3(.1031,.1030,.0973));
    p3 += dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
}
float noise2(vec2 q) {
    vec2 f=fract(q);
    vec2 a=f*f*(3.-2.*f);
    vec2 i=floor(q);
    return mix(mix(hash(i),hash(i+vec2(1,0)),a.x),mix(hash(i+vec2(0,1)),hash(i+1.),a.x),a.y);
}
void vertex() {
    p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    n=normalize(MODEL_NORMAL_MATRIX*NORMAL);
    paint=INSTANCE_CUSTOM;
    local=VERTEX;
    facing=NORMAL;
}
void fragment() {
    vec3 an=abs(n);
    vec2 uv=an.y>.67?p.xz:vec2(an.x>an.z?p.z:p.x,p.y);
    vec3 col=paint.rgb;
    float kind=paint.a;
    float grain=noise2(uv*19.);
    float wash=.63*noise2(uv*1.52)+.37*noise2(uv*5.2);
    float tone=.81+.24*wash+.07*grain;
    if(street) {
        float x=p.x;
        float y=-p.z;
        float spill=3.*noise2(uv*.15);
        float border=max(abs(x+6.)-72.,y-48.);
        border=min(border,max(abs(x-92.)-20.,abs(y-4.)-29.));
        border=min(border,max(abs(x+18.)-24.,abs(y-114.)-9.));
        border=min(border,max(abs(x+100.)-14.,abs(y+2.)-7.));
        vec2 texel=(vec2(x,y)+vec2(240.5,120.5))/vec2(481.,361.);
        float road=texture(ways,texel).r;
        float wild=smoothstep(.18,1.8,min(road,border)+spill*.4-.58);
        col=mix(vec3(.685,.593,.475),vec3(.355,.434,.214),wild);
        float line=1.-smoothstep(.025,.17,abs(road+.24));
        col*=1.-.28*line;
        col*=1.-.11*(1.-smoothstep(.015,.17,abs(road+1.15)));
        col=mix(col,vec3(.56,.455,.35),smoothstep(.15,.48,1.-an.y));
        col*=.87+.21*noise2(uv*.18)+.11*wash;
        kind=wild>.65?0.:1.;
        if(an.y<.85){kind=0.; col=vec3(.51,.415,.326)*(.52+.51*noise2(uv*.25));}
    }
    if(kind>.5 && kind<4.5) {
        bool floor_tile=kind<1.5;
        bool small=kind>2.5;
        vec2 size=floor_tile?vec2(.78,.42):(small?vec2(.36,.17):vec2(.94,.445));
        vec2 q=(uv+.015*(wash-.5))/size;
        vec2 fw=max(fwidth(q),vec2(.001));
        q.x+=floor(q.y)*.5;
        float block=hash(floor(q));
        vec2 f=fract(q);
        vec2 edge=min(f,1.-f)*size;
        float joint=min(edge.x,edge.y);
        float aa=max(fw.x*size.x,fw.y*size.y)*.5;
        float mask=1.-smoothstep(.002,.016+aa,joint+aa*.45);
        float detail=1.-smoothstep(.055,.26,aa);
        tone*=1.+detail*(.15*(block-.5)-.27*mask+.055*step(.96,f.y));
        if(kind>3.5) {
            col=mix(col,vec3(.21,.33,.515),mod(floor(q.y)+floor(q.x),2.));
        }
    } else if(kind>4.5 && kind<5.5) {
        vec2 tile=uv*vec2(5.4,3.4);
        float fade=1.-smoothstep(.15,.83,max(fwidth(tile).x,fwidth(tile).y));
        tone*=1.+fade*(.16*cos(tile.x*6.283)+.17*(fract(tile.y)-.65)+.1*(hash(floor(tile))-.5));
    } else if(kind>5.5 && kind<6.5) {
        tone*=.85+.25*noise2(uv*vec2(3.4,48.)+wash);
    } else if(kind>6.5 && kind<7.5) {
        tone*=.9+.11*cos(24.*uv.x+2.*wash);
    } else if(kind>7.5 && kind<8.5) {
        tone*=.68+.48*noise2(uv*2.4);
    }
    if(!street && kind<8.5) {
        float base=1.-smoothstep(.0,.93,p.y-2.);
        tone*=1.-base*(.16+.15*wash);
        vec3 side=(vec3(.5)-abs(local))*(1.-abs(facing))+abs(facing);
        float edge=min(side.x,min(side.y,side.z));
        tone+=.054*(1.-smoothstep(.0,.022,edge))*step(0.,edge);
    }
    if(abs(p.x)<4.2 && p.z<.1 && p.z> -9.7) {
        tone*=.5+.5*smoothstep(2.6,4.92,abs(p.z+4.8));
    }
    col*=tone;
    if(!OUTPUT_IS_SRGB){col=pow(max(col,vec3(0.)),vec3(2.2));}
    ALBEDO=col;
    ROUGHNESS=kind>8.5?.43:.88;
    SPECULAR=kind>8.5?.48:.13;
    if(kind>9.5) {EMISSION=vec3(1.,.41,.082)*1.17;}
}
