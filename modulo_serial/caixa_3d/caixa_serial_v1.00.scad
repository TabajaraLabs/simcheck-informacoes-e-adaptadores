// Caixa do SIMCHECK SERIAL: serve para a placa CLONE e para a placa PICO 2 (mesmo contorno, mesmos furos)
// So muda o painel da frente, que desliza na ranhura. Fecha com 4 parafusos M3 x 16, por baixo.
// Tabajara Labs, 01/01/2027. Medidas em mm. Origem: canto da placa, face de baixo; y=0 e a frente.
peca = "base";      // base, tampa, painel_clone, painel_pico_soldado, painel_pico_soquete, montagem
$fn = 48;
// ---- placa
W = 100; H = 92; PZ = 1.6; furos = [[5,5],[95,5],[5,87],[95,87]];
idc_y = [9.6, 82.4]; idc_z = [1.2, 11.42];         // vao dos conectores de 50 vias
// ---- caixa
g = 0.6; t = 2.4; tf = 4.0;                        // folga, parede, parede da frente (com ranhura)
fundo = 2.4; pe = 5.6; alto = 21.4; teto = 2.4;    // pe = altura dos apoios; alto = espaco interno acima de z=0
zs = 11.4;                                         // plano em que a tampa encontra a base
x0 = -g-t; x1 = W+g+t; y0 = -g-tf; y1 = H+g+t; zb = -pe-fundo; zt = alto+teto;
pf = 0.15;                                         // folga geral de encaixe
// painel da frente
px = [30, 87]; pe_ = 1.6; py = -3.3; aba = 2; pz = [-2.6, 18.9];   // vao, espessura, face de fora, aba na ranhura
ran = pe_ + 0.35;
parafuso = 3.4; cabeca = 6.6; rosca = 2.7;         // M3 rosqueando direto no plastico

module cx(a,b,c,d,e,f){ translate([a,c,e]) cube([b-a,d-c,f-e]); }
module arred(z0,z1,r=4){ translate([0,0,z0]) linear_extrude(z1-z0) offset(r) offset(-r) translate([x0,y0]) square([x1-x0,y1-y0]); }
module miolo(z0,z1){ translate([0,0,z0]) linear_extrude(z1-z0) offset(1.6) offset(-1.6) translate([-g,-g]) square([W+2*g,H+2*g]); }
module vaos(){
    for (a=[[x0-1,1],[W-1,x1+1]]) cx(a[0],a[1],idc_y[0],idc_y[1],idc_z[0],idc_z[1]);          // 50 vias, dos dois lados
    cx(px[0],px[1],y0-1,0.5,pz[0],pz[1]);                                                    // frente
    cx(px[0]-aba-pf,px[1]+aba+pf,py-0.1,py-0.1+ran,pz[0]-aba-pf,pz[1]+aba+pf);               // ranhura do painel
}
module base(){
    difference(){
        union(){
            difference(){ arred(zb,zs); miolo(-pe,zs+1); }
            for(f=furos) translate([f[0],f[1],-pe-0.5]) cylinder(d=8.4,h=pe+0.5);
        }
        vaos();
        for(f=furos) translate([f[0],f[1],zb-1]){ cylinder(d=parafuso,h=30); cylinder(d=cabeca,h=1+3.4); }
        for(a=[x0,x1]) cx(a-0.01-(a==x1?0.5:0),a+0.01+(a==x0?0.5:0),idc_y[0]-2,idc_y[1]+2,zs-0.5,zs+1);   // alivio da junta
    }
}
module anel(z0,z1,a,b){ translate([0,0,z0]) linear_extrude(z1-z0) difference(){ offset(1.6) offset(-1.6) translate([-a,-a]) square([W+2*a,H+2*a]); translate([-b,-b]) square([W+2*b,H+2*b]); } }
module labio(){   // encaixa por dentro da base e alinha a tampa
    difference(){
        union(){ anel(zs-2,zs+0.6,g-pf,g-1.5); anel(zs,zs+1.8,g+0.6,g-1.5); }
        cx(x0,x1,idc_y[0]-1,idc_y[1]+1,zs-3,zs+3); cx(px[0]-4,px[1]+4,y0,2,zs-3,zs+3);
    }
}
module tampa(){
    difference(){
        union(){
            difference(){ arred(zs,zt); miolo(zs-1,alto); }
            for(f=furos) translate([f[0],f[1],PZ+0.1]) cylinder(d=8.4,h=alto-PZ+0.5);
            labio();
        }
        vaos();
        for(f=furos) translate([f[0],f[1],0]) cylinder(d=rosca,h=PZ+13.5);
        // rebaixo para etiqueta, como no modulo original, e gravacao
        translate([20,18,zt-0.6]) linear_extrude(1) offset(2) square([60,38]);
        translate([50,74,zt-0.6]) linear_extrude(1) text("SIMCHECK SERIAL",size=6.5,halign="center",valign="center",font="Liberation Sans:style=Bold");
        translate([50,64.5,zt-0.6]) linear_extrude(1) text("Tabajara Labs",size=4.5,halign="center",valign="center",font="Liberation Sans:style=Bold");
        translate([9,46,zt-0.6]) rotate(90) linear_extrude(1) text("50 VIAS",size=4,halign="center",valign="center",font="Liberation Sans:style=Bold");
        translate([91,46,zt-0.6]) rotate(-90) linear_extrude(1) text("50 VIAS",size=4,halign="center",valign="center",font="Liberation Sans:style=Bold");
    }
}
module placa_painel(){ cx(px[0]-aba,px[1]+aba,py,py+pe_,pz[0]-aba,pz[1]+aba); }
module grava(x,z,s,t){ translate([x,py+0.4,z]) rotate([90,0,0]) linear_extrude(1) text(t,size=s,halign="center",valign="center",font="Liberation Sans:style=Bold"); }
module leds(){ for(x=[73.27,80.27]) translate([x,0,7.6]) rotate([90,0,0]) cylinder(d=4.2,h=10); grava(73.27,12.6,2.8,"RX"); grava(80.27,12.6,2.8,"TX"); }
module painel(qual){
    difference(){
        placa_painel(); leds();
        if(qual=="clone"){ cx(33.4,66.6,y0-1,0,0.9,14.9); }
        else { z = qual=="soldado" ? 6.36 : 14.86; h = 7.4; 
               hull() for(x=[45.2,54.8]) for(k=[-1,1]) translate([x,1,z+k*(h/2-1.5)]) rotate([90,0,0]) cylinder(r=1.5,h=10);
               grava(50,qual=="soldado"?13:5,4,"USB"); }
    }
}
if(peca=="base") base();
else if(peca=="tampa") rotate([180,0,0]) tampa();
else if(peca=="painel_clone") rotate([90,0,0]) painel("clone");
else if(peca=="painel_pico_soldado") rotate([90,0,0]) painel("soldado");
else if(peca=="painel_pico_soquete") rotate([90,0,0]) painel("soquete");
else if(peca=="m_base") base(); else if(peca=="m_tampa") tampa();
else if(peca=="m_clone") painel("clone"); else if(peca=="m_soldado") painel("soldado"); else if(peca=="m_soquete") painel("soquete");
else { color("gainsboro") base(); color("gainsboro",0.5) tampa(); painel("clone"); }
