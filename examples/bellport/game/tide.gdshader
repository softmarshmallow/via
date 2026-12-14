shader_type spatial;
uniform bool still = false;
varying vec2 pos;
void vertex(){pos=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;}
void fragment(){
    float t=still ? 0. : TIME;
    vec2 p=pos;
    float a=sin(p.x*1.35+sin(p.y*3.14)*.6+t*.67);
    float b=sin(p.y*5.92+p.x*.41+1.95*a+t*.87);
    float c=sin(p.y*10.6+p.x*1.93+t*1.3+a);
    float q=.5+.5*sin(p.y*.49+a*.55+t*.23);
    vec3 tint=mix(vec3(.075,.35,.43),vec3(.12,.56,.59),q);
    float f=pow(1.-clamp(dot(VIEW,NORMAL),0.,1.),3.);
    ALBEDO=tint*(.95+.04*b+.05*c);
    EMISSION=vec3(.51,.78,.8)*(.33*f+.38*smoothstep(1.76,2.,b+c));
    ROUGHNESS=.41;
    SPECULAR=.25;
}
