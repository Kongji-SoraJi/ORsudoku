from __future__ import print_function
from __future__ import print_function
import sys
import math
import colorama
from ORsudoku import sudoku
from ortools.sat.python import cp_model
from array import *
from colorama import Fore,Back,init
init()

class squishdoku(sudoku):
	"""A class used to implement squishdoku puzzles. A QQ is a 7-by-7 grid with nine square regions, where the regions share cells on their border. Digits are usually 1-9, and must be different in each row, column and box."""
	
	def __init__(self,boardSizeRoot=3,irregular=None,digitSet=None):
		self.boardSizeRoot = boardSizeRoot
		self.boardWidth = (boardSizeRoot-1)*(boardSizeRoot-1)+boardSizeRoot

		self._constraintInitialized = []
		self._constraintNegative = []
		self._propertyInitialized = []
		
		if digitSet is None:
			self.digits = {x for x in range(1,self.boardSizeRoot*self.boardSizeRoot+1)}
		else:
			self.digits = digitSet
		self.maxDigit = max(self.digits)
		self.minDigit = min(self.digits)
		self.digitRange = self.maxDigit - self.minDigit

		self.model = cp_model.CpModel()
		self.cellValues = []
		self.allVars = []
		self.candTests = [[[None for k in range(len(self.digits))] for j in range(self.boardWidth)] for i in range(self.boardWidth)]
		self.candToExclude=[]
		
		# Create the variables containing the cell values
		for rowIndex in range(self.boardWidth):
			tempArrayCell = []
			tempArrayBase = []
			for colIndex in range(self.boardWidth):
				tempCell = self.model.NewIntVar(self.minDigit,self.maxDigit,'cellValue{:d}{:d}'.format(rowIndex,colIndex))
				if (self.maxDigit - self.minDigit) >= self.boardWidth:	# If base digit set is not continguous, force values
					self.model.AddAllowedAssignments([tempCell],[(x,) for x in self.digits])
					# Note: no need to force values on cellValues, because they will be tied to base
				tempArrayCell.append(tempCell)
			self.cellValues.insert(rowIndex,tempArrayCell)
						
		# Create rules to ensure rows and columns have no repeats for the BASE digits
		for rcIndex in range(self.boardWidth):
			self.model.AddAllDifferent([self.cellValues[rcIndex][crIndex] for crIndex in range(self.boardWidth)]) 	# Rows
			self.model.AddAllDifferent([self.cellValues[crIndex][rcIndex] for crIndex in range(self.boardWidth)]) 	# Columns

		# NOW deal with regions. Default to boxes. Needed to get all variables set up.
		self.regions = []
		if irregular is None:
			self.__setBoxes()
		
	def __setBoxes(self):
		# Create rules to ensure boxes have no repeats
		for rowBox in range(self.boardSizeRoot):
			for colBox in range(self.boardSizeRoot):
				tempCellArray = []
				tempCellIndexArray = []
				for rowIndex in range(self.boardSizeRoot):
					for colIndex in range(self.boardSizeRoot):
						tempCellArray.append(self.cellValues[(self.boardSizeRoot-1)*rowBox+rowIndex][(self.boardSizeRoot-1)*colBox+colIndex])
						tempCellIndexArray.append(((self.boardSizeRoot-1)*rowBox+rowIndex,(self.boardSizeRoot-1)*colBox+colIndex))
				self.model.AddAllDifferent(tempCellArray)					# Squares
				self.regions.append(tempCellIndexArray)
			
	def setRegion(self,inlist):
		# Allow setting of irregular regions
		inlist =self._procCellList(inlist)
		self.regions.append(inlist)
		self.model.AddAllDifferent([self.cellValues[x[0]][x[1]] for x in self.regions[-1]])
		
	def getRegions(self,row,col):
		# Returns a list of all regions containing a cell
		return [i for i in range(len(self.regions)) if (row,col) in self.regions[i]]
		
	def printCurrentSolution(self,value_source=None):
		if value_source is None:
			value_source = self.solver
		dW = max([len(str(x)) for x in self.digits])
		for rowIndex in range(self.boardWidth):
			for colIndex in range(self.boardWidth):
				if (rowIndex % (self.boardWidth-1) != 0 and rowIndex % (self.boardSizeRoot-1) == 0) or (colIndex % (self.boardWidth-1) != 0 and colIndex % (self.boardSizeRoot-1) == 0):
					print(Fore.MAGENTA + '{:d}'.format(value_source.Value(self.cellValues[rowIndex][colIndex])).rjust(dW) + Fore.RESET,end = " ")
				else:
					print('{:d}'.format(value_source.Value(self.cellValues[rowIndex][colIndex])).rjust(dW),end = " ")
			print()
		print()
		
	def preparePrintVariables(self):
		consolidatedCellValues = []
		for tempArray in self.cellValues:
			consolidatedCellValues = consolidatedCellValues + tempArray
		return consolidatedCellValues