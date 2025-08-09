# -*- coding: utf-8 -*-
"""
Created on Thu Dec 28 17:05:33 2017

@author: Kei Hagiwara
"""

import powersys as ps
import time
import random
import numpy as np
import pandas as pd
import multiprocessing
import matplotlib.pyplot as plt
import networkx as nx
import os

def flatten(bs):
    iset = set()
    for b in bs:
        iset |= set(b)
    return iset

#今回の系統はとても小さいので，逐次的に最適解を探索可能
def optimize(nw):#最適化関数
    min_loss=float('inf')
    switches = nw.get_switches()
    for s in switches:
        closed_switches = switches - set([s])
        nw.set_switch_states(closed_switches)
        IV = nw.calc_ts_powerflow()
        current = abs(IV[0])
        voltage = abs(IV[1])
        if current.max().max() > 300:
            print 'Current error'
            continue
        if voltage.max().max() >6724 or voltage.min().min()<6476:
            print 'Voltage error'
            continue
        loss=nw.calc_loss(current)
        dayloss = sum(loss)
        print dayloss
        if dayloss < min_loss:
            min_loss=dayloss
            optimal_config=closed_switches
    return min_loss, optimal_config

#PVnodeの場所の描画
def draw_graph_PV(nw, ax=None, pos=None, with_len=False, prog='kk'):
    draw_nodes = nx.draw_networkx_nodes
    draw_edges = nx.draw_networkx_edges
    draw_labels = nx.draw_networkx_labels

    if ax is None:
        ax = plt.gca()

    branches = [e for e in nw.branches_iter()]
    G = nx.Graph(branches)
    if pos is None:
        pos = nw.layout(with_len=with_len, prog=prog)
    sources = set(nw.get_sources())
    buses = set(nw.buses) - sources
    sources2 = set(PVnode)
    closed_switch_bs = []
    open_switch_bs = []
    line_bs = []
    for u,v in nw.branches_iter():
        if nw.branches[u][v].has_switch:
            if nw.is_closed_switch(u,v):
                closed_switch_bs.append((u,v))
            else:
                open_switch_bs.append((u,v))
        else:
            line_bs.append((u,v))
    nodes = draw_nodes(G,pos,list(buses),node_color='darkgrey',node_shape='s',ax=ax)
    if nodes is not None:
        nodes.set_edgecolor('k')
        nodes.set_linewidth(0.6)
    nodes = draw_nodes(G,pos,list(sources),node_color='limegreen',node_shape='s',ax=ax)
    nodes = draw_nodes(G,pos,list(sources2),node_color='red',node_shape='s',ax=ax)
    if nodes is not None:
        nodes.set_edgecolor('k')
        nodes.set_linewidth(0.6)
    draw_edges(G,pos,closed_switch_bs,width=1,edge_color='r',style='-',ax=ax)
    draw_edges(G,pos,open_switch_bs,width=1,edge_color='r',style='--',ax=ax)
    draw_edges(G,pos,line_bs,width=1,edge_color='k',linestyle='-',ax=ax)
    labels = {n:str(n) for n in G.nodes()}
    draw_labels(G, pos, labels, font_size=8, font_family='serif', ax=ax)


if __name__ == '__main__':#メイン関数
    #系統モデルの読み込み
    dirpath='networkfile'#ディレクトリ指定
    nw=ps.Network(dirpath,format='xml',mode='dynamic')#系統モデルの読み込み

    #負荷とPV容量の設定
    #負荷
    flist = list()
    loadnode_list = list()
    total_load = 0
    for s in nw.get_sources():
        file = 'networkfile/pattern/Sample-L.csv'#LOADファイルの指定
        nw._build_tree(s)
        buses = flatten(nw.trees_cache[s]['branches'])

#        nw.buses[34].load.S[:,0]=369.329/3.+0.j
#        nw.buses[39].load.S[:,0]=38689.7/3.+0.j
#        nw.buses[14].load.S[:,0]=7320.34/3.+0.j
#        nw.buses[19].load.S[:,0]=16765.757/3.+0.j
#        nw.buses[24].load.S[:,0]=8403.31/3.+0.j
#        nw.buses[69].load.S[:,0]=11374.2/3.+0.j
#        nw.buses[44].load.S[:,0]=170058.727/3.+0.j
#        nw.buses[49].load.S[:,0]=27960.1/3.+0.j
#        nw.buses[54].load.S[:,0]=55282.187/3.+0.j
#        nw.buses[8].load.S[:,0]=11876.7/3.+0.j

        # nw.buses[34].load.capacity=np.array([369.329])
        # nw.buses[39].load.capacity=np.array([38689.7])
        # nw.buses[14].load.capacity=np.array([7320.34])
        # nw.buses[19].load.capacity=np.array([16765.757])
        # nw.buses[24].load.capacity=np.array([8403.31])
        # nw.buses[69].load.capacity=np.array([11374.2])
        # nw.buses[74].load.capacity=np.array([2360.26])
        # nw.buses[44].load.capacity=np.array([170058.727])
        # nw.buses[49].load.capacity=np.array([27960.1])
        # nw.buses[54].load.capacity=np.array([55282.187])
        # nw.buses[8].load.capacity=np.array([11876.7])


        for bus in buses:
            if isinstance(nw.buses[bus], ps.component.Transformer):
                if nw.buses[bus].load.capacity != 0:
                    print bus, nw.buses[bus].load.capacity
                    flist.append([bus, 'load', file])
                    loadnode_list.append(bus)
                    total_load += nw.buses[bus].load.capacity

    #PV容量
    total_PV = 0
     #ランダムに設置する場合
    #number = []
    PVnode = random.sample(loadnode_list,5) #5→ノードの数
     #場所を指定して設置する場合
    #PVnode = [34,29,74]
    # PVnode = [6,39,69]

    for bus in PVnode:
        file = 'networkfile/pattern/Sample-PV.csv'
        flist.append([bus, 'generator', file])
        nw.buses[bus].generator.capacity = np.array([250000.])#指定したノードの容量設定
        total_PV += nw.buses[bus].generator.capacity.sum()

    nw.update_tsdata(flist)
    print 'Load:%s, PV:%s' %(total_load,total_PV)

    IV = nw.calc_ts_powerflow()#潮流計算
    current = abs(IV[0])
    voltage = abs(IV[1])

    #逐次最適化
    start = time.time()
    loss, optimal_config = optimize(nw)#最適構成での電力損失量を代入←これは関数
    nw.set_switch_states(optimal_config)
    print loss, nw.get_switches('open')#ロスの値と開閉器の場所を表示

    elapsed_time = time.time() - start#計算時間計算
    print elapsed_time

    #タブーサーチ
    start = time.time()
    loss, optimal_config = nw.optimize(method='lsa',n_jobs=1)#これはnetwork.py内のメソッド
    nw.set_switch_states(optimal_config)
    print loss, nw.get_switches('open')

    elapsed_time = time.time() - start
    print elapsed_time

    #PV設置場所の表示
    # PVnode_print = str(PVnode)
    # print PVnode_print

    #I・Vの時系列データの取り出し
    #nw.set_switch_states(optimal_config)
    #IV_result = nw.calc_ts_powerflow()
    #I_result = pd.DataFrame(data = abs(IV_result[0]))
    #V_result = pd.DataFrame(data = abs(IV_result[1]))
    #I_result.to_csv("I_opt_PV8_10.csv")
    #V_result.to_csv("V_opt_PV8_10.csv")

    #PV設置場所の図示
    # draw_graph_PV(nw)
    # plt.show()

    #系統図表示
    # pos = nw.layout(with_len=False, prog='neato')
    # fig, ax = plt.subplots()
    # ps.draw_network(nw, [optimal_config], pos=pos, ax=ax) # initial config
    # ax.set_title('config1')
    # ax.set_aspect('equal')
    # ax.axis('off')

#output result(optimal_config & loss)
    # f = open('C:\\Users\\Desktop\\proB\\result_for_20210729.csv', 'w')
    # f.write('%s\n' % loss)
    # for w in optimal_switches:
    #     strs = '%s,%s\n' % (w[0], w[1])
    #     f.write(strs)
    # f.close()
