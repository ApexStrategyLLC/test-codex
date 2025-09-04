<?php
namespace Joomla\Component\Mipetition\Site\Dispatcher;

defined('_JEXEC') or die;

use Joomla\CMS\Dispatcher\ComponentDispatcher;
use Joomla\CMS\Dispatcher\ComponentDispatcherFactoryInterface;
use Joomla\CMS\Extension\ComponentInterface;

/**
 * Dispatcher for the Mi Petition component (site).
 */
class Dispatcher extends ComponentDispatcher implements ComponentDispatcherFactoryInterface
{
    /**
     * Create the dispatcher for the component.
     *
     * @param   ComponentInterface  $component  The component instance.
     *
     * @return ComponentDispatcher
     */
    public function createDispatcher(ComponentInterface $component): ComponentDispatcher
    {
        return new self($component);
    }
}
