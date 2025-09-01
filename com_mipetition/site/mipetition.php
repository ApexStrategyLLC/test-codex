<?php
\defined('_JEXEC') or die;

use Joomla\CMS\Dispatcher\ComponentDispatcherFactoryInterface;
use Joomla\CMS\Factory;

$container  = Factory::getContainer();
$dispatcher = $container->get(ComponentDispatcherFactoryInterface::class)
    ->createDispatcher($container->getExtensionManager()->getComponent('com_mipetition'));
$dispatcher->dispatch();
