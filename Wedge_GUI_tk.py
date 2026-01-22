# -*- coding: utf-8 -*-
"""
Created on Sun Jul 21 12:06:49 2024

@author: Violetta Sharoglazova
"""

#%% Imports

import imp
import numpy as np
import tkinter as tk
import ConvenienceFunctions.utility_functions as uf

from tqdm import tqdm
from copy import copy
from PIL import Image, ImageTk
from PIL import Image as PILimage
from matplotlib import cm

#%% Define Triangle Area on Image

def Triangle_On_Image (Points, image):
    
    x = np.arange(image.shape[1])
    y = np.arange(image.shape[0])
    
    X,Y = np.meshgrid(x, y)
    
    x0, y0 = Points[0]
    x1, y1 = Points[1]
    
    dx = x1 - x0
    dy = y1 - y0
    stepsize = dy / dx
    
    x_steps1 = int(x0)
    x_steps2 = int(len(x) - x0)
    
    y_1 = np.linspace(y0 - stepsize*x_steps1, y0, x_steps1)
    y_2 = np.linspace(y0, y0 - stepsize*x_steps2, x_steps2)
    y_line = np.concatenate((y_1, y_2))
    
    sign = np.sign(y0 - y1)
    if sign == -1:
        ind = (Y >= y_line)
    else:
        ind = (Y <= y_line)
        
    ind = np.logical_and(ind, Y <= y1)

    return ind

#%% Rotate image

def rotate(image, theta, center=(0, 0), fillcolor=None):
    im = PILimage.fromarray(image.astype('float64'))
    im_rot = im.rotate(theta, center = center, fillcolor = fillcolor)
    image_rot = np.array(im_rot)
    return image_rot

#%% Open Image, Background Image, and Extract Parameters

folder = 'C:/Users/Professional/Desktop/Chaos experiments/VS105_Wedge_35_09.07.2024_21-31/'

IndInd = np.load(folder + 'Ind.npy')
Grid   = np.load(folder + 'Grid.npy')

with open(folder+'/parameters.txt', 'rb') as file:
    Parameters = imp.load_source('Parameters', '', file)
    
    num_cols = Parameters.m
    num_rows = Parameters.n
    
    ROI_X = (Parameters.Basler_ROI)[0][2]
    ROI_Y = (Parameters.Basler_ROI)[0][3]
    ROI_width  = (Parameters.Basler_ROI)[0][0]
    ROI_height = (Parameters.Basler_ROI)[0][1]
    
    CycleNum = Parameters.CycleNum
    
    x0 = Parameters.x0
    x1 = Parameters.x1
    
    exp_time = Parameters.exp_time
    
    LED_exp_time = Parameters.exp_time_LED
    
    theta = Parameters.angle   # degrees



theta_rad = theta / 180 * np.pi
# rotation matrix
R = np.array([[np.cos(theta_rad), -np.sin(theta_rad)], [np.sin(theta_rad), np.cos(theta_rad)]])

# Determine Mean Value of Background
Background = np.load(folder + f'cam1_exp-{exp_time}_background.npy')
MeanBckgrn = np.mean (Background)

# Pump spot positions
Grid[:,0] = Grid[:,0] - ROI_X
Grid[:,1] = Grid[:,1] - ROI_Y

#% Open LED Image, Choose Points and Plot Defined Image

LED_image = (np.load(folder + f'cam1_exp-{LED_exp_time}_LED_image.npy'))
LED_image = LED_image[ROI_Y : ROI_Y + ROI_height, ROI_X : ROI_X + ROI_width]
LED_img_rot = rotate(LED_image, theta)

CreateNewTriangle = False   # set True if you want to pick new points to define triangle
TrianglePoints_Path = folder + 'Triangle_Points'
Points = uf.LoadPoints (TrianglePoints_Path, LED_img_rot, Redefine=CreateNewTriangle)

Inds = Triangle_On_Image (Points, LED_img_rot)
LED_img_rot [~Inds] = np.nan
LED_image_cut = rotate(LED_img_rot, -theta, fillcolor = np.nan)

Grid = Grid @ R
    
#% Load all images

SlcX = np.arange (Inds.shape[1]) [ np.sum (Inds,axis=0) > 0 ]
SlcX = slice ( SlcX[0], SlcX[-1])

SlcY = np.arange (Inds.shape[0]) [ np.sum (Inds,axis=1) > 0 ]
SlcY = slice ( SlcY[0], SlcY[-1])

IndsCut = copy ( Inds ) [SlcY, SlcX]

# Subtract slice index values from grid
Grid -= [SlcX.start, SlcY.start]

# Flip Y axis
Grid [:,1] = len(IndsCut) - Grid [:,1]
IndsCut = np.flip(IndsCut, axis=0)

# CycleNum = 10
# Grid = Grid[:10]

Images = []

for i in tqdm(range(CycleNum)):
    
    Image = np.load(folder + f'cam1_exp-{exp_time}_image' + str(i) +'.npy') [SlcY, SlcX]
    Image = Image.astype('float64')
    
    Image = np.flip (Image, axis=0)

    Image [~IndsCut] = 0 #np.nan
    
    # Image /= uf.no_overflow_mean(Image)*np.size(Image)
    Mean = uf.no_overflow_mean(Image)
    
    Cutoff = 50*Mean
    
    Image [ Image > Cutoff ] = Cutoff
    
    Image /= Cutoff
    
    Image = cm.gnuplot(Image/np.nanmax(Image))
    Image = (Image/np.max(Image)*255).astype(np.uint8)
    
    Image = PILimage.fromarray(Image)
    
    Images.append(Image)
    
#%% Function to find the closest point

def find_closest_point(click_x, click_y, positions):
    
    distances = [np.sqrt((x - click_x)**2 + (y - click_y)**2) for x, y in positions]
    
    closest_index = np.argmin(distances)
    
    return closest_index

#%% GUI

def on_click(event):
    
    click_x, click_y = event.x, event.y

    # Convert Tkinter canvas coordinates to image coordinates
    canvas_width  = canvas.winfo_width()
    canvas_height = canvas.winfo_height()

    x_data = click_x / canvas_width * img_width
    y_data = click_y / canvas_height * img_height

    closest_index = find_closest_point(x_data, y_data, Grid)
    highlight_pos = Grid[closest_index]

    display_image(Images[closest_index], highlight_pos=highlight_pos)

def display_image(Image, highlight_pos=None):
    
    global current_image_id
    global highlight_circle_id
    
    if current_image_id: 
        canvas.delete(current_image_id)
    
    root.TK_Image = TK_Image = ImageTk.PhotoImage ( master = canvas, image=Image )
    
    current_image_id = canvas.create_image \
                    (0, 0, anchor=tk.NW, image=TK_Image)

    if not highlight_pos is None:
        
        if highlight_circle_id:  
            canvas.delete(highlight_circle_id)
        
        canvas_width  = canvas.winfo_width()
        canvas_height = canvas.winfo_height()

        x_canvas = highlight_pos[0] / img_width * canvas_width
        y_canvas = highlight_pos[1] / img_height * canvas_height

        radius = 10
        highlight_circle_id = canvas.create_oval(
            x_canvas - radius, y_canvas - radius, 
            x_canvas + radius, y_canvas + radius,
            outline='red', width=2 )

current_image_id    = None
highlight_circle_id = None

img_width, img_height = Images[0].size

root = tk.Tk()
root.title("Quantum Wedge")

canvas = tk.Canvas(root, width = img_width, height = img_height, bg = "#000000")
canvas.pack(fill=tk.BOTH, expand=True)

display_image(Images[0])

# canvas.bind("<Button-1>", on_click)
canvas.bind("<Motion>", on_click)

root.mainloop()